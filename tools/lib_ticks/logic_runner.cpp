// Library logic runner (task gemrb-library-logic-runner-build): runs a batch of logic-only scenarios on
// GemRB's core as a library, in one process, with no window, Python or frame pacing.
//
// Usage: logic_runner <cfg> <commands> [first]
//   <cfg>      a GemRB cfg with UseAsLibrary=1 and GameType=darksun (tools/lib_runner.py writes one)
//   <commands> the batch as tab-separated command lines (tools/lib_runner.py turns scenario JSON into them):
//                SCN name                 start a scenario: a new game (Interface::LoadGame(nullptr))
//                PARTY n                  0: the demo protagonist; n: pregen party n (dspregen.2da rows)
//                PREGLOBAL name value     SetGlobal before any script runs
//                AREA area x y            load the area, move the party there (x y -1: keep positions)
//                GLOBAL name value        SetGlobal after the travel (start.globals)
//                ITEM res                 CreateItem on Player1 (start.items)
//                DO who action            GameScript::ExecuteString on Player<who> (0: the area)
//                TICKS n                  step n game ticks (15 a second)
//                UNTIL n trigger          step ticks until the trigger holds (area context), at most n
//                EXPECT label trigger     evaluate the trigger now (area context)
//                WATCH name               print this global at END (scenario "watch")
//                END                      the scenario is over
//   [first]    index of the first SCN to run (tools/lib_runner.py restarts after a crash with the next one)
// Prints "RUN ..." lines: scn, expect ok/FAIL, until ok/TIMEOUT, error, crash, end (with times).
//
// One tick is what GlobalTimer::Update does when the game is not fading or in a frozen dialog
// (UpdateFog, UpdateEffects, UpdateProjectiles, AdvanceTime(1), RealTime++), then Game::UpdateScripts
// (Interface::GameLoop). Left out: the party banter, area comments and bored sounds (CheckPartyBanter,
// CheckAreaComment, CheckBored), which only start dialogs and play sounds. Findings: .okf/testing/gemrb-library-mode.md.

#include "GameData.h"
#include "Game.h"
#include "GameScript/GameScript.h"
#include "GameScript/GSUtils.h"
#include "GUI/GameControl.h"
#include "Interface.h"
#include "InterfaceConfig.h"
#include "Logging/Loggers/Stdio.h"
#include "Logging/Logging.h"
#include "Map.h"
#include "ScriptEngine.h"
#include "Scriptable/Actor.h"
#include "TableMgr.h"
#include "ie_stats.h"

#include <windows.h>

#include <chrono>
#include <clocale>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

using namespace GemRB;
using Clock = std::chrono::steady_clock;

// Library mode has no GUI script engine, but the core still calls it (pcf_xp's LUCommon.CanLevelUp on
// every PC, the death and party windows, ...) and most callers do not check for null. This stub answers
// every call with a null Parameter (Value<T>() gives T{}) and counts the calls by function.
class NullScriptEngine : public ScriptEngine {
public:
	std::map<std::string, int> calls;
	bool Init() override { return true; }
	bool LoadScript(const std::string&) override { return false; }
	Parameter RunFunction(const char* module, const char* function, const FunctionParameters&, bool) override
	{
		calls[std::string(module) + "." + function]++;
		return Parameter();
	}
	bool ExecString(const std::string&, bool) override { return false; }
};

// Interface::guiscript and Interface::StartGameControl are private and library mode uses neither: reach
// them through member pointers made by explicit template instantiations (access is not checked there,
// [temp.spec]). This ties the runner to the 0.9.5 class layout.
struct GuiScriptTag {
	using type = PluginHolder<ScriptEngine> Interface::*;
	friend type Member(GuiScriptTag);
};
struct StartGameControlTag {
	using type = GameControl* (Interface::*)();
	friend type Member(StartGameControlTag);
};
template<typename Tag, typename Tag::type M>
struct MemberOf {
	friend typename Tag::type Member(Tag) { return M; }
};
template struct MemberOf<GuiScriptTag, &Interface::guiscript>;
template struct MemberOf<StartGameControlTag, &Interface::StartGameControl>;

static double Seconds(Clock::time_point since)
{
	return std::chrono::duration<double>(Clock::now() - since).count();
}

static std::vector<std::string> Split(const std::string& line, size_t maxParts)
{
	std::vector<std::string> parts;
	size_t start = 0;
	while (parts.size() + 1 < maxParts) {
		size_t tab = line.find('\t', start);
		if (tab == std::string::npos) break;
		parts.push_back(line.substr(start, tab - start));
		start = tab + 1;
	}
	parts.push_back(line.substr(start));
	return parts;
}

static void TickOnce(void*)
{
	Game* game = core->GetGame();
	Map* cur = game->GetCurrentArea();
	if (cur) {
		cur->UpdateFog(); // the visibility map: Map::SetPriority activates only actors on visible cells
		cur->UpdateEffects();
		cur->UpdateProjectiles();
	}
	game->AdvanceTime(1);
	game->RealTime++;
	game->UpdateScripts();
}

struct ExecCtx {
	Scriptable* who;
	const std::string* action;
};
static void ExecOnce(void* p)
{
	auto* ctx = static_cast<ExecCtx*>(p);
	GameScript::ExecuteString(ctx->who, *ctx->action);
}

// Dialogs crash library mode (BeginDialog -> SetCutSceneMode -> the null WindowManager): run engine code
// under SEH, so the batch reports the crash instead of dying silently. After one the process state is
// suspect, so the runner exits and tools/lib_runner.py restarts it with the next scenario.
static bool Guarded(void (*fn)(void*), void* ctx, DWORD* code)
{
	__try {
		fn(ctx);
		return true;
	} __except (*code = GetExceptionCode(), EXCEPTION_EXECUTE_HANDLER) {
		return false;
	}
}

struct Runner {
	Interface* gemrb = nullptr;
	std::shared_ptr<NullScriptEngine> stub;
	std::string scn;
	std::vector<std::string> watch;
	int fails = 0;
	long ticks = 0;
	Clock::time_point t0;
	double setup = -1;

	[[noreturn]] void Crash(const std::string& what, DWORD code)
	{
		std::printf("RUN crash %s code=%08lx during %s\n", scn.c_str(), code, what.c_str());
		std::fflush(stdout);
		TerminateProcess(GetCurrentProcess(), 3);
		std::abort();
	}

	void Error(const std::string& msg)
	{
		fails++;
		std::printf("RUN error %s\n", msg.c_str());
	}

	bool Tick(int n)
	{
		DWORD code = 0;
		if (setup < 0) setup = Seconds(t0);
		for (int i = 0; i < n; i++) {
			if (!Guarded(TickOnce, nullptr, &code)) Crash("tick " + std::to_string(ticks), code);
			ticks++;
		}
		return true;
	}

	Scriptable* Who(int who)
	{
		Game* game = core->GetGame();
		if (who == 0) return game->GetCurrentArea();
		return game->FindPC(static_cast<unsigned int>(who));
	}

	void Exec(Scriptable* who, const std::string& action)
	{
		DWORD code = 0;
		ExecCtx ctx { who, &action };
		if (!Guarded(ExecOnce, &ctx, &code)) Crash(action, code);
	}

	void SetGlobal(const std::string& name, const std::string& value)
	{
		Game* game = core->GetGame();
		game->locals[ieVariable(name)] = static_cast<ieDword>(std::stol(value));
	}

	bool Eval(const std::string& trigger)
	{
		Map* map = core->GetGame()->GetCurrentArea();
		return map && GameScript::EvaluateString(map, trigger.c_str()) != 0;
	}

	void NewGame()
	{
		core->LoadGame(nullptr, static_cast<GAMVersion>(0));
		if (!core->GetGame()) {
			std::printf("RUN crash %s: no game loaded\n", scn.c_str());
			std::exit(1);
		}
		GameControl* gc = core->GetGameControl();
		if (!gc) gc = (gemrb->*Member(StartGameControlTag()))();
		// a new GameControl starts with scripts frozen (Map::UpdateScripts stops before the actor scripts)
		gc->SetDialogueFlags(DF_FREEZE_SCRIPTS, BitOp::NAND);
		core->GetGame()->SetControlStatus(CS_PARTY_AI, BitOp::OR); // SetupGame.py's GS_PARTYAI
		// leak check: a new game has only the GAM's globals, whatever ran before it in this process
		std::printf("RUN fresh globals=%zu gametime=%u\n", core->GetGame()->locals.size(), unsigned(core->GetGame()->GameTime));
	}

	// SetupGame.CreateParty: the dspregen.2da rows of that party join as Player1-n and learn their
	// psionic powers (columns 3+). Not done here: the kit abilities (GUICommon.ResolveClassAbilities)
	// and the voice set.
	void Party(int party)
	{
		if (party == 0) {
			if (gamedata->LoadCreature(ResRef("protagon"), 1, false, static_cast<CREVersion>(0)) < 0) {
				Error("protagon.cre not found");
				return;
			}
			core->GetGame()->FindPC(1u)->SetBase(IE_STR, 14);
			return;
		}
		AutoTable tab = gamedata->LoadTable(ResRef("dspregen"));
		if (!tab) {
			Error("no dspregen.2da");
			return;
		}
		int slot = 0;
		for (TableMgr::index_t r = 0; r < tab->GetRowCount(); r++) {
			if (std::atoi(tab->QueryField(r, 0).c_str()) != party) continue;
			slot++;
			if (gamedata->LoadCreature(ResRef(tab->QueryField(r, 1)), slot, false, static_cast<CREVersion>(0)) < 0) {
				Error("pregen CRE " + tab->QueryField(r, 1) + " not found");
				continue;
			}
			Actor* pc = core->GetGame()->FindPC(static_cast<unsigned int>(slot));
			for (TableMgr::index_t c = 3; c < tab->GetColumnCount(r); c++) {
				const std::string& spl = tab->QueryField(r, c);
				if (spl != "*") pc->LearnSpell(ResRef(spl), 0);
			}
		}
		if (!slot) Error("no pregen party " + std::to_string(party));
	}

	void Area(const std::string& area, int x, int y)
	{
		Game* game = core->GetGame();
		Map* map = game->GetMap(ResRef(area), true);
		if (!map) {
			Error("area " + area + " did not load");
			return;
		}
		// Map::InitActors returns early in library mode, so the area's own actors have no map (GetCurrentArea()
		// is null) and Map::UpdateScripts skips them: do what it does. An area a script travels to later
		// stays like that.
		for (int i = map->GetActorCount(true); i--;) {
			Actor* actor = map->GetActor(i, true);
			if (actor->GetCurrentArea() != map) actor->SetMap(map);
		}
		for (int i = 0; i < game->GetPartySize(false); i++) {
			Actor* pc = game->GetPC(i, false);
			pc->AreaName = ResRef(area);
			Point pos = x < 0 ? pc->Pos : Point(x, y);
			MoveBetweenAreasCore(pc, ResRef(area), pos, -1, true);
		}
		// actors inside the viewport always get a script update (Scriptable::TickScripting): centre it on
		// Player1, as the game view does after the harness's LeaveAreaLUA (cfg Width/Height as the harness's)
		if (game->GetPartySize(false)) {
			core->GetGameControl()->MoveViewportTo(game->GetPC(0, false)->Pos, true);
		}
	}

	void End()
	{
		double total = Seconds(t0);
		if (setup < 0) setup = total;
		for (const auto& name : watch) {
			std::printf("RUN watch %s=%u\n", name.c_str(), core->GetGame()->GetGlobal(ieVariable(name), 0));
		}
		std::printf("RUN end %s %s setup_s=%.3f run_s=%.3f ticks=%ld\n", scn.c_str(), fails ? "FAIL" : "PASS",
			    setup, total - setup, ticks);
		std::fflush(stdout);
	}

	void Line(const std::string& line)
	{
		auto cmd = Split(line, 2);
		const std::string& op = cmd[0];
		if (op == "PARTY") {
			Party(std::atoi(cmd[1].c_str()));
		} else if (op == "PREGLOBAL" || op == "GLOBAL") {
			auto a = Split(cmd[1], 2);
			SetGlobal(a[0], a[1]);
		} else if (op == "AREA") {
			auto a = Split(cmd[1], 3);
			Area(a[0], std::atoi(a[1].c_str()), std::atoi(a[2].c_str()));
		} else if (op == "ITEM") {
			Exec(Who(1), "CreateItem(\"" + cmd[1] + "\",0,0,0)");
		} else if (op == "DO") {
			auto a = Split(cmd[1], 2);
			Scriptable* who = Who(std::atoi(a[0].c_str()));
			if (!who) {
				Error("no actor " + a[0] + " for " + a[1]);
				return;
			}
			Exec(who, a[1]);
		} else if (op == "INFO") { // debugging: why does an actor (not) run its scripts
			Map* map = core->GetGame()->GetCurrentArea();
			Actor* a = map ? map->GetActorByScriptName(ieVariable(cmd[1])) : nullptr;
			if (!a) {
				std::printf("RUN info %s: none\n", cmd[1].c_str());
				return;
			}
			std::printf("RUN info %s: pos=%d,%d flags=%x scheduled=%d visible=%d explore=%d gametime=%u state=%x stance=%d area=%d timestop=%d\n", cmd[1].c_str(), a->Pos.x, a->Pos.y,
				    unsigned(a->GetInternalFlag()), a->Schedule(core->GetGame()->GameTime, false), map->IsVisible(a->Pos),
				    int(core->GetGame()->GetPC(0, false)->Modified[IE_EXPLORE]), unsigned(core->GetGame()->GameTime),
				    unsigned(a->GetStat(IE_STATE_ID)), int(a->GetStance()), a->GetCurrentArea() == map, int(core->GetGame()->TimeStoppedFor(a)));
		} else if (op == "WATCH") {
			watch.push_back(cmd[1]);
		} else if (op == "TICKS") {
			Tick(std::atoi(cmd[1].c_str()));
		} else if (op == "UNTIL") {
			auto a = Split(cmd[1], 2);
			int limit = std::atoi(a[0].c_str());
			int n = 0;
			while (!Eval(a[1]) && n < limit) {
				Tick(1);
				n++;
			}
			bool ok = Eval(a[1]);
			if (!ok) fails++;
			std::printf("RUN until %s ticks=%d %s\n", ok ? "ok" : "TIMEOUT", n, a[1].c_str());
		} else if (op == "EXPECT") {
			auto a = Split(cmd[1], 2);
			bool ok = Eval(a[1]);
			if (!ok) fails++;
			std::printf("RUN expect %s %s\n", ok ? "ok" : "FAIL", a[0].c_str());
		} else {
			Error("unknown command " + op);
		}
	}
};

int main(int argc, char** argv)
{
	if (argc < 3) {
		std::fprintf(stderr, "usage: logic_runner <cfg> <commands> [first]\n");
		return 2;
	}
	setlocale(LC_ALL, "");
	int first = argc > 3 ? std::atoi(argv[3]) : 0;
	std::ifstream in(argv[2]);
	if (!in) {
		std::fprintf(stderr, "logic_runner: cannot read %s\n", argv[2]);
		return 2;
	}

	auto tInit = Clock::now();
	const char* cfgArgv[] = { "logic_runner", "-c", argv[1] };
	auto cfg = LoadFromArgs(3, const_cast<char**>(cfgArgv));
	ToggleLogging(true);
	AddLogWriter(createStdioLogWriter());
	Runner run;
	run.gemrb = new Interface(std::move(cfg));
	run.stub = std::make_shared<NullScriptEngine>();
	run.gemrb->*Member(GuiScriptTag()) = run.stub;
	std::printf("RUN init_s=%.3f\n", Seconds(tInit));

	int index = -1;
	bool active = false;
	std::string line;
	while (std::getline(in, line)) {
		if (!line.empty() && line.back() == '\r') line.pop_back();
		if (line.empty()) continue;
		if (line.rfind("SCN\t", 0) == 0) {
			index++;
			active = index >= first;
			if (!active) continue;
			run.scn = line.substr(4);
			run.fails = 0;
			run.watch.clear();
			run.ticks = 0;
			run.setup = -1;
			run.t0 = Clock::now();
			std::printf("RUN scn %d %s\n", index, run.scn.c_str());
			std::fflush(stdout);
			run.NewGame();
		} else if (!active) {
			continue;
		} else if (line == "END") {
			run.End();
			active = false;
		} else {
			run.Line(line);
		}
	}
	for (const auto& [name, count] : run.stub->calls) {
		std::printf("RUN guiscript %s x%d\n", name.c_str(), count);
	}
	std::fflush(stdout);
	// skip the engine's teardown: the process ends here
	TerminateProcess(GetCurrentProcess(), 0);
	return 0;
}
