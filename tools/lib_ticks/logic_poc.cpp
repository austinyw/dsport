// Proof of concept (task gemrb-library-logic-runner): drive GemRB's core as a library, with no window,
// Python or frame pacing, and step game ticks as fast as the CPU allows.
//
// Usage: logic_poc <cfg> [area] [ticks] [action ...]
//   <cfg>    a GemRB cfg with UseAsLibrary=1 and GameType=darksun (tools/lib_ticks.py writes one)
//   [area]   start area (default: the GAM's start area)
//   [ticks]  game ticks to step (default 15000 = 1000 s of game time)
//   [action] GameScript actions run by Player1 before the ticks (e.g. SetGlobalTimer("X","GLOBAL",30))
// Prints the start-up time, the time per 1000 ticks, GameTime and Player1's HP and STR, and each
// global the actions name (as "global NAME = value").
//
// One tick is what GlobalTimer::Update does when the game is not fading or in a frozen dialog
// (UpdateEffects, UpdateProjectiles, AdvanceTime(1), RealTime++), then Game::UpdateScripts
// (Interface::GameLoop). The new game is Interface::LoadGame(nullptr) (the default GAM, as
// GemRB.LoadGame(None)) plus Player1 "protagon" (as SetupGame.py's party 0): without a PC,
// Game::UpdateScripts calls the GUI script's DeathWindow, and there is no GUI script engine here.

#include "GameData.h"
#include "Game.h"
#include "GameScript/GameScript.h"
#include "GUI/GameControl.h"
#include "Interface.h"
#include "InterfaceConfig.h"
#include "Logging/Loggers/Stdio.h"
#include "Logging/Logging.h"
#include "Map.h"
#include "ScriptEngine.h"
#include "Scriptable/Actor.h"
#include "ie_stats.h"

#include <chrono>
#include <clocale>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <regex>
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
// [temp.spec]). Scriptable::TickScripting reads core->GetGameControl()->Viewport() on every tick, so a
// GameControl (a View, no window or video needed) must exist; it also holds the DialogHandler.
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

int main(int argc, char** argv)
{
	if (argc < 2) {
		std::fprintf(stderr, "usage: logic_poc <cfg> [area] [ticks] [action ...]\n");
		return 2;
	}
	setlocale(LC_ALL, "");
	auto t0 = Clock::now();
	const char* cfgArgv[] = { "logic_poc", "-c", argv[1] };
	auto cfg = LoadFromArgs(3, const_cast<char**>(cfgArgv));
	ToggleLogging(true);
	AddLogWriter(createStdioLogWriter());
	auto* gemrb = new Interface(std::move(cfg));

	auto stub = std::make_shared<NullScriptEngine>();
	gemrb->*Member(GuiScriptTag()) = stub;

	core->LoadGame(nullptr, static_cast<GAMVersion>(0));
	Game* game = core->GetGame();
	if (!game) {
		std::fprintf(stderr, "POC: no game loaded\n");
		return 1;
	}
	(gemrb->*Member(StartGameControlTag()))();
	if (gamedata->LoadCreature(ResRef("protagon"), 1, false, static_cast<CREVersion>(0)) < 0) {
		std::fprintf(stderr, "POC: protagon.cre not found\n");
		return 1;
	}
	Actor* pc = game->GetPC(0, false);
	ResRef area = argc > 2 && argv[2][0] != '-' ? ResRef(argv[2]) : game->CurrentArea;
	pc->AreaName = area;
	Map* map = game->GetMap(area, true);
	if (!map) {
		std::fprintf(stderr, "POC: area %s did not load\n", area.c_str());
		return 1;
	}
	if (pc->GetCurrentArea() != map) { // the GAM's area was loaded before Player1 existed
		map->AddActor(pc, true);
	}
	// a new GameControl starts with scripts frozen (Map::UpdateScripts stops before the actor scripts)
	core->GetGameControl()->SetDialogueFlags(DF_FREEZE_SCRIPTS, BitOp::NAND);
	int ticks = argc > 3 ? std::atoi(argv[3]) : 15000;

	std::vector<std::string> globals;
	const std::regex globalArg(R"re("([^"]+)"\s*,\s*"GLOBAL")re", std::regex::icase);
	for (int i = 4; i < argc; i++) {
		GameScript::ExecuteString(pc, argv[i]);
		const std::string action = argv[i];
		for (std::sregex_iterator m(action.begin(), action.end(), globalArg), end; m != end; ++m) {
			globals.push_back((*m)[1].str());
		}
	}
	double startup = Seconds(t0);
	ieDword time0 = game->GameTime.load();

	auto t1 = Clock::now();
	for (int i = 0; i < ticks; i++) {
		Map* cur = game->GetCurrentArea();
		if (cur) {
			cur->UpdateEffects();
			cur->UpdateProjectiles();
		}
		game->AdvanceTime(1);
		game->RealTime++;
		game->UpdateScripts();
	}
	double run = Seconds(t1);
	std::printf("POC diag dlgflags=%x pc_on_map=%d inparty=%u pending_action=%d current=%d\n",
		    unsigned(core->GetGameControl()->GetDialogueFlags()), pc->GetCurrentArea() == map,
		    unsigned(pc->InParty), pc->GetNextAction() != nullptr, pc->GetCurrentAction() != nullptr);

	std::printf("POC area=%s startup_s=%.3f ticks=%d run_s=%.3f ms_per_1000_ticks=%.1f realtime_x=%.0f\n",
		    area.c_str(), startup, ticks, run, ticks ? run * 1e6 / ticks : 0.0,
		    run > 0 ? ticks / 15.0 / run : 0.0);
	std::printf("POC gametime %u -> %u, Player1 hp=%d str=%d area=%s\n", time0, game->GameTime.load(),
		    int(pc->GetStat(IE_HITPOINTS)), int(pc->GetStat(IE_STR)), pc->AreaName.c_str());
	for (const auto& name : globals) {
		std::printf("POC global %s = %u\n", name.c_str(), game->GetGlobal(ieVariable(name), 0));
	}
	for (const auto& [name, count] : stub->calls) {
		std::printf("POC guiscript %s x%d\n", name.c_str(), count);
	}
	std::fflush(stdout);

	delete core->GetGame();
	core->SetGame(nullptr);
	VideoDriver.reset();
	delete gemrb;
	return 0;
}
