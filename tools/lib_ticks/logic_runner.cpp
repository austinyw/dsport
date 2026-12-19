// Library logic runner (task gemrb-library-logic-runner-build): runs a batch of logic-only scenarios on
// GemRB's core as a library, in one process, with no window, Python or frame pacing.
//
// Usage: logic_runner <cfg> <commands> [first]
//   <cfg>      a GemRB cfg with UseAsLibrary=1 and GameType=darksun (tools/lib_runner.py writes one)
//   <commands> the batch as tab-separated command lines (tools/lib_runner.py turns scenario JSON into them):
//                SCN name                 start a scenario: a new game (Interface::LoadGame(nullptr))
//                PARTY n                  0: the demo protagonist; n: pregen party n (dspregen.2da rows)
//                PREGLOBAL name value     SetGlobal before any script runs
//                AREA area x y            load the area, move the party there (x y -1: keep positions; area
//                                         empty: the game's start area, where the party joined)
//                GLOBAL name value        SetGlobal after the travel (start.globals)
//                ITEM res                 CreateItem on Player1 (start.items)
//                DO who action            GameScript::ExecuteString on Player<who> (0: the area)
//                PARTYDO action           the same on every party member ("move", "jump" steps)
//                TICKS n                  step n game ticks (15 a second)
//                UNTIL n trigger          step ticks until the trigger holds (area context), at most n
//                EXPECT label trigger     evaluate the trigger now (area context)
//                WATCH name               print this global at END (scenario "watch")
//                END                      the scenario is over
//   [first]    index of the first SCN to run (tools/lib_runner.py restarts after a crash with the next one)
//   <commands> "-": interactive (task gemrb-live-mcp, tools/gemrb_mcp.py): commands come from stdin, every
//              command is live (no SCN needed), and each reply ends with "RUN ready". Extra commands there:
//                NEW                      a new game (as SCN, without a scenario name)
//                ACTORS                   the current area's actors, one "RUN actor" line each
//                ACTOR name               one actor in full: stats, scripts, dialog, action queue, locals
//                GLOBALS [prefix]         the game's globals (names starting with prefix, case ignored)
//                EVAL who trigger         a trigger in the context of who (0 / area, PlayerN, n, a script name)
//                PY code                  Python in the real GUIScript engine (started on first use): an
//                                         expression prints "RUN py <repr>", statements "RUN py ok"
//                PYHEX hex                the same, the code as hex-encoded UTF-8 (multi-line code)
//                DOAS who action          an action on who, as DO but who may be a script name
//                AREAINFO                 the current area: name, game time, dialog/fade state, actor count
// Prints "RUN ..." lines: scn, area, travel (a later area's actors given their map), expect ok/FAIL,
// until ok/TIMEOUT, error, crash, end (with times).
//
// One tick is what GlobalTimer::Update does when the game is not fading or in a frozen dialog
// (UpdateFog, UpdateEffects, UpdateProjectiles, AdvanceTime(1), RealTime++), then Game::UpdateScripts
// (Interface::GameLoop), then the actors' animations (Map::DrawMap's UpdateDrawingState), on a game clock
// that the tick steps (InstallGameClock). Left out: the party banter, area comments and bored sounds (CheckPartyBanter,
// CheckAreaComment, CheckBored), which only start dialogs and play sounds. Findings: .okf/testing/gemrb-library-mode.md.

#include "GameData.h"
#include "Game.h"
#include "GameScript/GameScript.h"
#include "GameScript/GSUtils.h"
#include "GUI/GameControl.h"
#include "GlobalTimer.h"
#include "Interface.h"
#include "InterfaceConfig.h"
#include "Logging/Loggers/Stdio.h"
#include "Logging/Logging.h"
#include "Inventory.h"
#include "Map.h"
#include "PluginMgr.h"
#include "SClassID.h"
#include "ScriptEngine.h"
#include "Scriptable/Actor.h"
#include "Strings/StringConversion.h"
#include "TableMgr.h"
#include "ie_stats.h"

#include <windows.h>
#include <dbghelp.h>
#pragma comment(lib, "dbghelp.lib")

#include <algorithm>
#include <atomic>
#include <iostream>
#include <chrono>
#include <clocale>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <vector>

using namespace GemRB;
using Clock = std::chrono::steady_clock;

// GemRB's Logger writes from its own thread (LogMsg only queues; Logger::Flush does not drain the queue),
// so a scenario's last action lines could come after its "RUN end", or never, when TerminateProcess ends
// the runner with lines still queued (task ds2-shake-log-race-residual: ds2_shake's ScreenShake line lost
// about 1 gate run in 3). Drain() queues a marker and waits until this writer sees it: the logging thread
// hands each message to every writer in queue order, so every earlier line has been written by then.
class DrainLogWriter : public Logger::LogWriter {
public:
	DrainLogWriter() : LogWriter(DEBUG) {}
	void WriteLogMessage(const Logger::LogMessage& msg) override
	{
		if (msg.owner == "LibDrain") seen.store(std::stoi(msg.message));
	}
	std::atomic<int> seen { 0 };
};
static std::shared_ptr<DrainLogWriter> drainWriter;

static void DrainLogs()
{
	static int mark = 0;
	if (!drainWriter) return;
	++mark;
	LogMsg(Logger::LogMessage(INTERNAL, "LibDrain", std::to_string(mark), LOG_FMT()));
	auto until = Clock::now() + std::chrono::seconds(10);
	while (drainWriter->seen.load() < mark && Clock::now() < until) {
		Sleep(1);
	}
	if (drainWriter->seen.load() < mark) std::printf("RUN drain timeout\n");
	FlushLogs();
	std::fflush(stdout);
}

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
// Interface::update_scripts: Interface::GameLoop sets it each frame (false while a dialog freezes scripts),
// and Interface::IsFreezed() is its negation. The runner skips GameLoop, so the flag stayed false and every
// game Animation::NextFrame held its frame as paused (task gemrb-library-runner-anim-clock).
struct UpdateScriptsTag {
	using type = bool Interface::*;
	friend type Member(UpdateScriptsTag);
};
template struct MemberOf<UpdateScriptsTag, &Interface::update_scripts>;
// Scriptable::actionQueue (protected): the interactive ACTOR/ACTORS commands report its length.
struct ActionQueueTag {
	using type = std::list<Action*> Scriptable::*;
	friend type Member(ActionQueueTag);
};
template struct MemberOf<ActionQueueTag, &Scriptable::actionQueue>;
static size_t Queued(const Scriptable* s)
{
	return (s->*Member(ActionQueueTag())).size();
}
// GlobalTimer's fade and shake state (private): the runner steps the fade as GlobalTimer::DoFadeStep does,
// without its WindowManager writes (no window manager in library mode). See LibTimerStep.
#define GLOBALTIMER_MEMBER(Tag, Type, name) \
	struct Tag { \
		using type = Type GlobalTimer::*; \
		friend type Member(Tag); \
	}; \
	template struct MemberOf<Tag, &GlobalTimer::name>;
GLOBALTIMER_MEMBER(FadeToCounterTag, tick_t, fadeToCounter)
GLOBALTIMER_MEMBER(FadeToFactorTag, unsigned short, fadeToFactor)
GLOBALTIMER_MEMBER(FadeOutFallbackTag, tick_t, fadeOutFallback)
GLOBALTIMER_MEMBER(FadeFromCounterTag, tick_t, fadeFromCounter)
GLOBALTIMER_MEMBER(FadeFromMaxTag, tick_t, fadeFromMax)
GLOBALTIMER_MEMBER(FadeFromFactorTag, unsigned short, fadeFromFactor)
GLOBALTIMER_MEMBER(ShakeCounterTag, int, shakeCounter)
#undef GLOBALTIMER_MEMBER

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

// The game clock (task gemrb-library-runner-anim-clock). GemRB times animations by GetMilliseconds()
// (globals.h: steady_clock::now(), which the MSVC STL reads through msvcp140's _Query_perf_counter and
// _Query_perf_frequency). Animation::NextFrame moves one frame per 1000/fps ms of that clock, so at runner
// speed (a tick takes about 0.03 ms) a death or an attack never ends. The runner replaces those imports
// in gemrb_core.dll's import table (and kernel32's QueryPerformanceCounter/Frequency, in case anything
// calls them directly) with a counter at 15 Hz that TickOnce steps once per tick: every GetMilliseconds()
// in the core then reads game time (66.67 ms a tick), the same in every run. The runner's own Clock
// (setup_s, run_s) stays on wall time: only the core's imports are replaced.
static long long gameClock = 15 * 1000; // start at 1000 s: Animation treats starttime 0 as unset
static long long __cdecl GameQueryPerfCounter() noexcept { return gameClock; }
static long long __cdecl GameQueryPerfFrequency() noexcept { return 15; }
static BOOL WINAPI GameQPC(LARGE_INTEGER* count)
{
	count->QuadPart = gameClock;
	return TRUE;
}
static BOOL WINAPI GameQPF(LARGE_INTEGER* freq)
{
	freq->QuadPart = 15;
	return TRUE;
}

// Points every import of `name` in `module` at `fn`; returns how many were replaced.
static int PatchImport(HMODULE module, const char* name, void* fn)
{
	auto* base = reinterpret_cast<BYTE*>(module);
	auto* dos = reinterpret_cast<IMAGE_DOS_HEADER*>(base);
	auto* nt = reinterpret_cast<IMAGE_NT_HEADERS*>(base + dos->e_lfanew);
	const IMAGE_DATA_DIRECTORY& dir = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
	if (!dir.VirtualAddress) return 0;
	int patched = 0;
	for (auto* imp = reinterpret_cast<IMAGE_IMPORT_DESCRIPTOR*>(base + dir.VirtualAddress); imp->Name; ++imp) {
		if (!imp->OriginalFirstThunk) continue;
		auto* names = reinterpret_cast<IMAGE_THUNK_DATA*>(base + imp->OriginalFirstThunk);
		auto* slots = reinterpret_cast<IMAGE_THUNK_DATA*>(base + imp->FirstThunk);
		for (; names->u1.AddressOfData; ++names, ++slots) {
			if (IMAGE_SNAP_BY_ORDINAL(names->u1.Ordinal)) continue;
			auto* byName = reinterpret_cast<IMAGE_IMPORT_BY_NAME*>(base + names->u1.AddressOfData);
			if (std::strcmp(reinterpret_cast<const char*>(byName->Name), name) != 0) continue;
			DWORD old;
			VirtualProtect(&slots->u1.Function, sizeof(slots->u1.Function), PAGE_READWRITE, &old);
			slots->u1.Function = reinterpret_cast<ULONG_PTR>(fn);
			VirtualProtect(&slots->u1.Function, sizeof(slots->u1.Function), old, &old);
			patched++;
		}
	}
	return patched;
}

static bool InstallGameClock()
{
	HMODULE coreDll = GetModuleHandleA("gemrb_core.dll");
	if (!coreDll) return false;
	int stl = PatchImport(coreDll, "_Query_perf_counter", reinterpret_cast<void*>(&GameQueryPerfCounter)) +
		PatchImport(coreDll, "_Query_perf_frequency", reinterpret_cast<void*>(&GameQueryPerfFrequency));
	int k32 = PatchImport(coreDll, "QueryPerformanceCounter", reinterpret_cast<void*>(&GameQPC)) +
		PatchImport(coreDll, "QueryPerformanceFrequency", reinterpret_cast<void*>(&GameQPF));
	std::printf("RUN clock stl=%d kernel32=%d\n", stl, k32);
	return stl == 2;
}

// Map::InitActors returns at once in library mode (core/Map.cpp, UseAsLibrary), so a loaded area's own actors
// have no map: GetCurrentArea() is null and Map::UpdateScripts skips them. Do what InitActors does, for the
// start area (Runner::Area) and for every area the party travels to later (TickOnce: LeaveAreaLUA and the
// like load it inside a tick). Returns how many actors it gave a map.
static int AdoptActors(Map* map)
{
	int n = 0;
	for (int i = map->GetActorCount(true); i--;) {
		Actor* actor = map->GetActor(i, true);
		if (actor && actor->GetCurrentArea() != map) {
			actor->SetMap(map);
			map->MarkVisited(actor);
			n++;
		}
	}
	return n;
}

// Map::InitActors without its library-mode early return. A travel (LeaveAreaLUA -> MoveBetweenAreasCore) loads
// the new area inside Game::UpdateScripts, whose map loop then gives the new map its first update at once; a
// just-loaded area's script runs on that first tick only (Scriptable::TickScripting), then every 16. In the game
// Game::LoadMap has called InitActors by then; in library mode the actors would still have no map, so that run
// sees InMyArea/Exists of the area's creatures false (D2RG44's init missed its block and waited ~50 ticks).
// InstallInitActors points the exported Map::InitActors at this, the way InstallGameClock swaps the clock.
static void LibInitActors(Map* map)
{
	AdoptActors(map);
}

// Points the exported gemrb_core.dll function `name` at `target` (x64: a member function's this arrives in rcx,
// as the replacement's first argument).
static bool PatchExport(const char* name, void* target)
{
	HMODULE coreDll = GetModuleHandleA("gemrb_core.dll");
	auto* fn = coreDll ? reinterpret_cast<BYTE*>(GetProcAddress(coreDll, name)) : nullptr;
	if (!fn) return false;
	if (fn[0] == 0xE9) { // an incremental-link jump stub: patch the body it jumps to
		INT32 rel;
		std::memcpy(&rel, fn + 1, 4);
		fn += 5 + rel;
	}
	// mov rax, target; jmp rax
	BYTE stub[12] = { 0x48, 0xB8, 0, 0, 0, 0, 0, 0, 0, 0, 0xFF, 0xE0 };
	auto addr = reinterpret_cast<ULONG_PTR>(target);
	std::memcpy(stub + 2, &addr, sizeof(addr));
	DWORD old;
	if (!VirtualProtect(fn, sizeof(stub), PAGE_EXECUTE_READWRITE, &old)) return false;
	std::memcpy(fn, stub, sizeof(stub));
	VirtualProtect(fn, sizeof(stub), old, &old);
	FlushInstructionCache(GetCurrentProcess(), fn, sizeof(stub));
	return true;
}

static bool InstallInitActors()
{
	return PatchExport("?InitActors@Map@GemRB@@QEAAXXZ", reinterpret_cast<void*>(&LibInitActors));
}

// Library mode has no WindowManager (core->GetWindowManager() is null), yet GameControl::SetCutSceneMode calls
// wm->SetCursorFeedback, and BeginDialog calls SetCutSceneMode(false) on every dialog start: a script's dialog
// (DSNARR's narrator after D1RG27's Zombie dies, range_mirror) crashed the runner. The cursor has no meaning
// here, so the exported WindowManager::SetCursorFeedback becomes a no-op that reports MOUSE_ALL (0).
static int LibSetCursorFeedback(void* /*wm*/, int /*feedback*/)
{
	return 0;
}

static bool InstallNoCursor()
{
	return PatchExport("?SetCursorFeedback@WindowManager@GemRB@@QEAA?AW4CursorFeedback@12@W4312@@Z",
		reinterpret_cast<void*>(&LibSetCursorFeedback));
}

// The area the viewport was last centred in: after a travel, centre it on Player1 in the new area, as the
// game view follows the party (the harness sets SF_CENTERONACTOR). Actors inside it always get a script update.
static Map* viewArea = nullptr;

static void FollowParty(Game* game)
{
	Map* cur = game->GetCurrentArea();
	if (!cur) return;
	int adopted = AdoptActors(cur);
	if (cur != viewArea && game->GetPartySize(false)) {
		core->GetGameControl()->MoveViewportTo(game->GetPC(0, false)->Pos, true);
		if (viewArea) {
			std::printf("RUN travel %s actors=%d\n", cur->GetScriptRef().c_str(), adopted);
		}
		viewArea = cur;
	}
}

// Map::DrawMap's part that is logic: it advances every actor's animations (and VVC overlays), visible
// or not. The stance switches that wait for an animation's end (IE_ANI_DIE -> TWITCH, the attack's hit
// frame) happen in Actor::UpdateActorState on the next tick, as in the game.
static void AdvanceAnimations(Game* game)
{
	Map* cur = game->GetCurrentArea();
	if (!cur) return;
	for (int i = 0, n = cur->GetActorCount(true); i < n; ++i) {
		Actor* actor = cur->GetActor(i, true);
		if (actor) actor->UpdateDrawingState();
	}
}

// GlobalTimer::UpdateViewport for one tick: the viewport pan and shake (DoStep) and the fade (DoFadeStep, whose
// WindowManager::FadeColor writes are left out). Returns true while a fade or shake is on: then
// GlobalTimer::Update runs no scripts and advances no game time. Without this a fade never ended in the runner,
// and Scriptable::ProcessActions, which stops after each action while IsFading(), ran a response one action per
// tick (D2RG44's arrival block, FadeToColor first, took ~50 ticks instead of 2).
static bool LibTimerStep(GlobalTimer& t)
{
	t.DoStep(1);
	tick_t& fadeTo = t.*Member(FadeToCounterTag());
	tick_t& fallback = t.*Member(FadeOutFallbackTag());
	tick_t& fadeFrom = t.*Member(FadeFromCounterTag());
	const tick_t fadeFromMax = t.*Member(FadeFromMaxTag());
	const bool shaking = t.*Member(ShakeCounterTag()) != 0;
	if (fallback > 0) {
		--fallback;
		if (fallback == 0) { // DoFadeStep: no fade out was scheduled, clear the fade colour and stop here
			return t.IsFading() || shaking;
		}
	}
	if (fadeTo) {
		if (fallback > 0) ++fallback;
		if (1 > fadeTo) {
			fadeTo = 0;
			t.*Member(FadeToFactorTag()) = 1;
		} else {
			fadeTo -= 1;
		}
	} else if (fadeFrom < fadeFromMax) {
		if (1 >= fadeFromMax - fadeFrom) {
			fadeFrom = fadeFromMax;
			t.*Member(FadeFromFactorTag()) = 1;
		} else {
			fadeFrom += 1;
		}
	}
	return t.IsFading() || t.*Member(ShakeCounterTag());
}

static void TickOnce(void*)
{
	gameClock++;
	{
		// Interface::GameLoop, before the scripts: the current area becomes the first selected PC's
		// (GameControl::ChangeMap), so a LeaveAreaLUA on Player1 takes the game to the new area. Nobody is
		// selected in the runner (EnterGame's selection is GUI script): Player1 stands in.
		Game* game = core->GetGame();
		const Actor* lead = core->GetFirstSelectedPC(true);
		if (!lead && game->GetPartySize(false)) lead = game->GetPC(0, false);
		if (lead) core->GetGameControl()->ChangeMap(lead, false);
	}
	FollowParty(core->GetGame());
	const GameControl* gc = core->GetGameControl();
	core->*Member(UpdateScriptsTag()) = !(gc && (gc->GetDialogueFlags() & DF_FREEZE_SCRIPTS));
	Game* game = core->GetGame();
	Map* cur = game->GetCurrentArea();
	if (LibTimerStep(core->timer)) {
		// GlobalTimer::Update while fading or shaking: no scripts and no game time, only the fog (once the
		// fade-out is over), the projectiles of a shake, and RealTime. The animations still advance (DrawMap).
		if (cur && !(core->timer.*Member(FadeToCounterTag()))) cur->UpdateFog();
		if (cur && core->timer.*Member(ShakeCounterTag())) cur->UpdateProjectiles();
		game->RealTime++;
		AdvanceAnimations(game);
		return;
	}
	if (cur) {
		cur->UpdateFog(); // the visibility map: Map::SetPriority activates only actors on visible cells
		cur->UpdateEffects();
		cur->UpdateProjectiles();
	}
	game->AdvanceTime(1);
	game->RealTime++;
	bool frozenBefore = gc && (gc->GetDialogueFlags() & DF_FREEZE_SCRIPTS);
	game->UpdateScripts();
	// TextScreen() pauses the game and sets EF_TEXTSCREEN; Interface::HandleEvents then runs
	// TextScreen.StartTextScreen, which the runner's stub does not. With the test cfg's SkipIntroVideos the port's
	// script skips a sequence (DS2's D2INTRO, the new game's first script line) and unpauses at once
	// (GamePause(0, 3)); a picture screen holds while the game is paused, so no game time passes either way.
	if (core->EventFlag & EF_TEXTSCREEN) {
		core->ResetEventFlag(EF_TEXTSCREEN);
		core->SetPause(PauseState::Off, PF_QUIET | PF_FORCED);
		std::printf("RUN textscreen %s closed\n", game->TextScreen.c_str());
	} else if (gc && !frozenBefore && (gc->GetDialogueFlags() & DF_FREEZE_SCRIPTS)) {
		std::printf("RUN frozen gametime=%u dialog=%d\n", unsigned(game->GameTime), int(gc->InDialog()));
	}
	FollowParty(game); // a travel in this tick: the new area's actors get their map before they draw
	AdvanceAnimations(game);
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
// Prints where the exception happened (module+offset and, from the pdbs next to the binaries, function
// and line) for up to 16 frames, so a crash can be traced without a debugger: "RUN crashframe ...".
static int CrashFrames(EXCEPTION_POINTERS* ep)
{
	HANDLE proc = GetCurrentProcess();
	SymSetOptions(SYMOPT_UNDNAME | SYMOPT_DEFERRED_LOADS | SYMOPT_LOAD_LINES);
	SymInitialize(proc, nullptr, TRUE);
	CONTEXT ctx = *ep->ContextRecord;
	STACKFRAME64 frame {};
	frame.AddrPC.Offset = ctx.Rip;
	frame.AddrPC.Mode = AddrModeFlat;
	frame.AddrFrame.Offset = ctx.Rbp;
	frame.AddrFrame.Mode = AddrModeFlat;
	frame.AddrStack.Offset = ctx.Rsp;
	frame.AddrStack.Mode = AddrModeFlat;
	const auto* rec = ep->ExceptionRecord;
	std::printf("RUN crashinfo addr=%p", rec->ExceptionAddress);
	if (rec->ExceptionCode == EXCEPTION_ACCESS_VIOLATION && rec->NumberParameters >= 2) {
		std::printf(" %s=%p", rec->ExceptionInformation[0] ? "write" : "read",
			reinterpret_cast<void*>(rec->ExceptionInformation[1]));
	}
	std::printf("\n");
	for (int i = 0; i < 16; i++) {
		if (!StackWalk64(IMAGE_FILE_MACHINE_AMD64, proc, GetCurrentThread(), &frame, &ctx, nullptr,
				SymFunctionTableAccess64, SymGetModuleBase64, nullptr) || !frame.AddrPC.Offset) break;
		DWORD64 pc = frame.AddrPC.Offset;
		char modname[MAX_PATH] = "?";
		DWORD64 base = SymGetModuleBase64(proc, pc);
		if (base) GetModuleFileNameA(reinterpret_cast<HMODULE>(base), modname, MAX_PATH);
		const char* mod = std::strrchr(modname, '\\');
		mod = mod ? mod + 1 : modname;
		alignas(SYMBOL_INFO) char buf[sizeof(SYMBOL_INFO) + 256] {};
		auto* sym = reinterpret_cast<SYMBOL_INFO*>(buf);
		sym->SizeOfStruct = sizeof(SYMBOL_INFO);
		sym->MaxNameLen = 255;
		DWORD64 disp = 0;
		const char* name = SymFromAddr(proc, pc, &disp, sym) ? sym->Name : "?";
		IMAGEHLP_LINE64 line { sizeof(IMAGEHLP_LINE64) };
		DWORD ldisp = 0;
		bool hasLine = SymGetLineFromAddr64(proc, pc, &ldisp, &line);
		std::printf("RUN crashframe %d %s+0x%llx %s+0x%llx %s:%lu\n", i, mod,
			static_cast<unsigned long long>(pc - base), name, static_cast<unsigned long long>(disp),
			hasLine ? line.FileName : "?", hasLine ? line.LineNumber : 0);
	}
	std::fflush(stdout);
	return EXCEPTION_EXECUTE_HANDLER;
}

static bool Guarded(void (*fn)(void*), void* ctx, DWORD* code)
{
	__try {
		fn(ctx);
		return true;
	} __except (*code = GetExceptionCode(), CrashFrames(GetExceptionInformation())) {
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

	// Interactive mode: who is 0 or "area" (the current area), PlayerN or a party slot number, or a script name
	// in the current area.
	Scriptable* Named(const std::string& who)
	{
		Game* game = core->GetGame();
		Map* map = game->GetCurrentArea();
		if (who.empty() || who == "0" || who == "area") return map;
		if (std::all_of(who.begin(), who.end(), ::isdigit)) return Who(std::atoi(who.c_str()));
		if (who.size() > 6 && _strnicmp(who.c_str(), "Player", 6) == 0) return Who(std::atoi(who.c_str() + 6));
		return map ? map->GetActor(ieVariable(who), 0) : nullptr;
	}

	static std::string Name(const Actor* a)
	{
		std::string s = MBStringFromString(a->GetName());
		for (char& c : s) {
			if (c == '"') c = '\'';
		}
		return s;
	}

	void ActorLine(const Actor* a)
	{
		std::printf("RUN actor %s name=\"%s\" pos=%d,%d hp=%d/%d ea=%u general=%u race=%u class=%u level=%u state=%x "
			    "stance=%d party=%d actions=%d dialog=%s script=%s\n",
			    a->GetScriptName().c_str(), Name(a).c_str(), a->Pos.x, a->Pos.y, int(a->GetStat(IE_HITPOINTS)),
			    int(a->GetStat(IE_MAXHITPOINTS)), unsigned(a->GetStat(IE_EA)), unsigned(a->GetStat(IE_GENERAL)),
			    unsigned(a->GetStat(IE_RACE)), unsigned(a->GetStat(IE_CLASS)), unsigned(a->GetStat(IE_LEVEL)),
			    unsigned(a->GetStat(IE_STATE_ID)), int(a->GetStance()), int(a->InParty),
			    int(Queued(a)) + (a->GetCurrentAction() != nullptr), a->GetDialog(GD_NORMAL).c_str(),
			    a->GetScript(0).c_str());
	}

	void Actors()
	{
		Map* map = core->GetGame()->GetCurrentArea();
		if (!map) {
			Error("no current area");
			return;
		}
		for (int i = 0, n = map->GetActorCount(true); i < n; ++i) {
			const Actor* a = map->GetActor(i, true);
			if (a) ActorLine(a);
		}
	}

	void ActorFull(const std::string& who)
	{
		const Scriptable* s = Named(who);
		const Actor* a = s ? Scriptable::As<Actor>(s) : nullptr;
		if (!a) {
			Error("no actor " + who);
			return;
		}
		ActorLine(a);
		std::printf("RUN actor_ac %d gid=%u internal=%x\n", int(a->GetStat(IE_ARMORCLASS)), unsigned(a->GetGlobalID()),
			    unsigned(a->GetInternalFlag()));
		std::string scripts;
		for (int i = 0; i < 8; i++) {
			ResRef r = a->GetScript(i);
			if (!r.IsEmpty()) scripts += " " + std::to_string(i) + "=" + r.c_str();
		}
		std::printf("RUN actor_scripts%s\n", scripts.c_str());
		const Action* cur = a->GetCurrentAction();
		std::printf("RUN actor_action current=%d queued=%zu\n", cur ? int(cur->actionID) : -1, Queued(a));
		// the inventory: every filled slot, the equipped weapon slot marked (Inventory::GetEquippedSlot)
		const int equipped = a->inventory.GetEquippedSlot();
		for (int i = 0, n = a->inventory.GetSlotCount(); i < n; ++i) {
			const CREItem* it = a->inventory.GetSlotItem(static_cast<ieDword>(i));
			if (it) {
				std::printf("RUN actor_item slot=%d %s flags=%x%s\n", i, it->ItemResRef.c_str(), unsigned(it->Flags),
					    i == equipped ? " equipped-weapon" : "");
			}
		}
		for (const auto& [name, value] : a->locals) {
			std::printf("RUN actor_local %s=%u\n", name.c_str(), unsigned(value));
		}
	}

	void Globals(const std::string& prefix)
	{
		std::vector<std::pair<std::string, ieDword>> rows;
		for (const auto& [name, value] : core->GetGame()->locals) {
			if (prefix.empty() || _strnicmp(name.c_str(), prefix.c_str(), prefix.size()) == 0) {
				rows.emplace_back(name.c_str(), value);
			}
		}
		std::sort(rows.begin(), rows.end());
		for (const auto& [name, value] : rows) {
			std::printf("RUN global %s=%u\n", name.c_str(), unsigned(value));
		}
	}

	void AreaInfo()
	{
		Game* game = core->GetGame();
		Map* map = game->GetCurrentArea();
		const GameControl* gc = core->GetGameControl();
		std::printf("RUN areainfo area=%s gametime=%u party=%d actors=%d dialog=%d frozen=%d fading=%d\n",
			    map ? map->GetScriptRef().c_str() : "-", unsigned(game->GameTime), game->GetPartySize(false),
			    map ? map->GetActorCount(true) : 0, gc ? int(gc->InDialog()) : 0,
			    gc ? int((gc->GetDialogueFlags() & DF_FREEZE_SCRIPTS) != 0) : 0, int(core->timer.IsFading()));
	}

	void NewGame()
	{
		viewArea = nullptr;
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

	// area "": the game's own start, as a scenario without start.area gets it: the party joined with
	// JP_INITPOS (Game::InitActorPos: startare.2da's area, startpos.2da's points), so Player1's AreaName
	void Area(std::string area, int x, int y)
	{
		Game* game = core->GetGame();
		if (area.empty()) {
			area = game->GetPartySize(false) ? game->GetPC(0, false)->AreaName.c_str() : game->CurrentArea.c_str();
		}
		Map* map = game->GetMap(ResRef(area), true);
		if (!map) {
			Error("area " + area + " did not load");
			return;
		}
		AdoptActors(map); // Map::InitActors' work, skipped in library mode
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
		viewArea = game->GetCurrentArea();
		std::printf("RUN area %s\n", area.c_str());
	}

	void End()
	{
		double total = Seconds(t0);
		if (setup < 0) setup = total;
		DrainLogs();   // the scenario's GemRB log lines before its RUN end (run_batch's log/no_log steps)
		for (const auto& name : watch) {
			std::printf("RUN watch %s=%u\n", name.c_str(), core->GetGame()->GetGlobal(ieVariable(name), 0));
		}
		std::printf("RUN end %s %s setup_s=%.3f run_s=%.3f ticks=%ld\n", scn.c_str(), fails ? "FAIL" : "PASS",
			    setup, total - setup, ticks);
		std::fflush(stdout);
	}

	// PY: the real GUIScript plugin (CPython with the GemRB module and the build's GUIScripts on sys.path),
	// started on first use as a side engine. The core keeps calling the stub, so a PY session ticks exactly
	// as the batch runner does; only the PY command reaches Python. Prints "RUN py <repr>" for an
	// expression, "RUN py ok" for statements, "RUN py error <traceback>" (lines joined by " | ").
	PluginHolder<ScriptEngine> python;
	bool pythonFailed = false;
	void Py(const std::string& src)
	{
		if (!python && !pythonFailed) {
			python = MakePluginHolder<ScriptEngine>(IE_GUI_SCRIPT_CLASS_ID);
			if (!python || !python->Init()) {
				python = nullptr;
				pythonFailed = true;
			} else {
				// no windows (LoadWindow crashed the runner with 0xc0000005), and the
				// game-flow calls act through Interface::GameLoop, which the runner never runs
				python->ExecString("import GemRB as _g\n"
						   "def _headless(name):\n"
						   "    def f(*a, **k):\n"
						   "        raise RuntimeError('GemRB.' + name + ': not in the headless runner')\n"
						   "    return f\n"
						   "for _n in ('LoadWindow', 'EnterGame', 'QuitGame', 'LoadGame', 'SaveGame', 'SetNextScript'):\n"
						   "    setattr(_g, _n, _headless(_n))\n"
						   // CreateView of a window (type 255) crashes the same way; other views load
						   "_cv = _g.CreateView\n"
						   "def _create_view(vid, vtype, *a, **k):\n"
						   "    if vtype == 255:\n"
						   "        raise RuntimeError('GemRB.CreateView of a window: not in the headless runner')\n"
						   "    return _cv(vid, vtype, *a, **k)\n"
						   "_g.CreateView = _create_view\n", false);
			}
			DrainLogs();
		}
		if (!python) {
			Error("no GUIScript engine (the GUIScript plugin did not load or Main.py Init failed; see the log)");
			return;
		}
		static const char hex[] = "0123456789abcdef";
		std::string enc;
		for (unsigned char c : src) {
			enc += hex[c >> 4];
			enc += hex[c & 15];
		}
		// Main.py sends sys.stdout to the GemRB log, so the reply goes straight to fd 1
		// as the REPL: a trailing expression statement gives the value
		std::string code = "import os as _o, traceback as _t, ast as _a\n"
				   "_src = bytes.fromhex('" + enc + "').decode('utf-8')\n"
				   "try:\n"
				   "    _m = _a.parse(_src, '<py>', 'exec')\n"
				   "    _last = _m.body.pop() if _m.body and isinstance(_m.body[-1], _a.Expr) else None\n"
				   "    exec(compile(_m, '<py>', 'exec'))\n"
				   "    _r = 'RUN py ' + (repr(eval(compile(_a.Expression(_last.value), '<py>', 'eval'))) if _last else 'ok')\n"
				   "except BaseException:\n"
				   "    _r = 'RUN py error ' + _t.format_exc().strip().replace('\\n', ' | ')\n"
				   "_o.write(1, (_r.replace('\\n', ' ') + '\\n').encode('utf-8', 'replace'))\n";
		DrainLogs();
		if (!python->ExecString(code, false)) {
			Error("PY: the wrapper itself failed (see the log)");
		}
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
		} else if (op == "PARTYDO") { // the "move" and "jump" steps: DSHarness runs the action on every PC
			Game* game = core->GetGame();
			for (int i = 1; i <= game->GetPartySize(false); i++) {
				Exec(Who(i), cmd[1]);
			}
		} else if (op == "INFO") { // debugging: why does an actor (not) run its scripts
			Map* map = core->GetGame()->GetCurrentArea();
			Actor* a = map ? map->GetActorByScriptName(ieVariable(cmd[1])) : nullptr;
			if (!a && cmd[1].rfind("Player", 0) == 0) { // a party member by slot
				a = core->GetGame()->FindPC(static_cast<unsigned int>(std::atoi(cmd[1].c_str() + 6)));
			}
			if (!a) {
				std::printf("RUN info %s: none\n", cmd[1].c_str());
				return;
			}
			std::printf("RUN info %s: pos=%d,%d flags=%x scheduled=%d visible=%d explore=%d gametime=%u state=%x stance=%d area=%d timestop=%d\n", cmd[1].c_str(), a->Pos.x, a->Pos.y,
				    unsigned(a->GetInternalFlag()), a->Schedule(core->GetGame()->GameTime, false), map->IsVisible(a->Pos),
				    int(core->GetGame()->GetPC(0, false)->Modified[IE_EXPLORE]), unsigned(core->GetGame()->GameTime),
				    unsigned(a->GetStat(IE_STATE_ID)), int(a->GetStance()), a->GetCurrentArea() == map, int(core->GetGame()->TimeStoppedFor(a)));
			// the stance animation (task gemrb-library-runner-anim-clock): deaths wait for its end
			CharAnimations* ca = a->GetAnims();
			const auto* parts = ca ? ca->GetAnimation(a->GetStance(), a->GetOrientation()) : nullptr;
			const Animation* first = parts && !parts->empty() ? parts->at(0).get() : nullptr;
			const GameControl* gc = core->GetGameControl();
			std::printf("RUN info dialog=%d flags=%x cutscene=%d area %s ticks=%u scriptticks=%u idle=%u action=%d id=%u\n",
				    gc->InDialog(), unsigned(gc->GetDialogueFlags()), int(core->InCutSceneMode()),
				    map->GetScriptRef().c_str(), unsigned(map->Ticks), unsigned(map->ScriptTicks), unsigned(map->IdleTicks),
				    map->GetCurrentAction() != nullptr, unsigned(map->GetGlobalID()));
			std::printf("RUN info %s: anims=%d frame=%d/%d end=%d\n", cmd[1].c_str(), ca != nullptr,
				    first ? int(first->GetCurrentFrameIndex()) : -1, first ? int(first->GetFrameCount()) : -1,
				    first ? int(first->endReached) : -1);
		} else if (op == "ACTORS") {
			Actors();
		} else if (op == "ACTOR") {
			ActorFull(cmd.size() > 1 ? cmd[1] : "");
		} else if (op == "GLOBALS") {
			Globals(cmd.size() > 1 ? cmd[1] : "");
		} else if (op == "AREAINFO") {
			AreaInfo();
		} else if (op == "PY") {
			Py(cmd.size() > 1 ? cmd[1] : "");
		} else if (op == "PYHEX") { // the same, the code hex-encoded UTF-8 (multi-line code on one command line)
			std::string src;
			const std::string& h = cmd.size() > 1 ? cmd[1] : "";
			for (size_t i = 0; i + 1 < h.size(); i += 2) {
				src += static_cast<char>(std::stoi(h.substr(i, 2), nullptr, 16));
			}
			Py(src);
		} else if (op == "EVAL") {
			auto a = Split(cmd[1], 2);
			Scriptable* who = Named(a[0]);
			if (!who || a.size() < 2) {
				Error("no scriptable " + a[0]);
				return;
			}
			std::printf("RUN eval %d %s\n", GameScript::EvaluateString(who, a[1].c_str()) != 0, a[1].c_str());
		} else if (op == "DOAS") {
			auto a = Split(cmd[1], 2);
			Scriptable* who = Named(a[0]);
			if (!who || a.size() < 2) {
				Error("no scriptable " + a[0]);
				return;
			}
			Exec(who, a[1]);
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
		} else if (op == "ANIM") {
			// ANIM <label> <who> <ticks> <stance> <min frames> (task walk-animation-glides): step <ticks> ticks
			// one at a time and expect the ticks the actor spends in <stance> to show at least <min frames>
			// distinct frame indices of its stance animation (as AdvanceAnimations draws it: GetAnimation
			// applies stances.2da). A figure whose cycle has one frame (or that never advances) glides.
			auto a = Split(cmd[1], 5);
			Actor* actor = Scriptable::As<Actor>(Named(a[1]));
			int n = std::atoi(a[2].c_str()), want = std::atoi(a[3].c_str()), minFrames = std::atoi(a[4].c_str());
			std::set<int> seen;
			int offStance = 0, frameCount = -1;
			for (int i = 0; actor && i < n; i++) {
				Tick(1);
				if (actor->GetStance() != want) {
					offStance++;
					continue;
				}
				CharAnimations* ca = actor->GetAnims();
				const auto* parts = ca ? ca->GetAnimation(actor->GetStance(), actor->GetOrientation()) : nullptr;
				const Animation* first = parts && !parts->empty() ? parts->at(0).get() : nullptr;
				if (!first) continue;
				seen.insert(int(first->GetCurrentFrameIndex()));
				frameCount = int(first->GetFrameCount());
			}
			bool ok = actor && int(seen.size()) >= minFrames;   // a bump (Movable::Backoff) is a tick or two of READY
			if (!ok) fails++;
			std::printf("RUN expect %s %s (anim=0x%04x stance=%d off_stance=%d cycle_frames=%d distinct=%d)\n",
				    ok ? "ok" : "FAIL", a[0].c_str(), actor ? unsigned(actor->GetStat(IE_ANIMATION_ID)) : 0u,
				    actor ? int(actor->GetStance()) : -1, offStance, frameCount, int(seen.size()));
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
	const bool live = std::strcmp(argv[2], "-") == 0;
	std::ifstream file;
	if (!live) file.open(argv[2]);
	std::istream& in = live ? std::cin : file;
	if (!live && !file) {
		std::fprintf(stderr, "logic_runner: cannot read %s\n", argv[2]);
		return 2;
	}

	if (!InstallGameClock()) {
		std::fprintf(stderr, "logic_runner: cannot replace the core's clock imports\n");
		return 2;
	}
	if (!InstallInitActors()) {
		std::fprintf(stderr, "logic_runner: cannot find Map::InitActors in gemrb_core.dll\n");
		return 2;
	}
	std::printf("RUN initactors patched\n");
	if (!InstallNoCursor()) {
		std::fprintf(stderr, "logic_runner: cannot find WindowManager::SetCursorFeedback in gemrb_core.dll\n");
		return 2;
	}
	auto tInit = Clock::now();
	const char* cfgArgv[] = { "logic_runner", "-c", argv[1] };
	auto cfg = LoadFromArgs(3, const_cast<char**>(cfgArgv));
	ToggleLogging(true);
	AddLogWriter(createStdioLogWriter());
	drainWriter = std::make_shared<DrainLogWriter>();
	AddLogWriter(Logger::WriterPtr(drainWriter));
	Runner run;
	run.gemrb = new Interface(std::move(cfg));
	run.stub = std::make_shared<NullScriptEngine>();
	run.gemrb->*Member(GuiScriptTag()) = run.stub;
	std::printf("RUN init_s=%.3f\n", Seconds(tInit));

	if (live) {
		// one reply block per command, ended by "RUN ready" after the command's log lines (DrainLogs)
		std::printf("RUN ready\n");
		std::fflush(stdout);
		std::string line;
		bool started = false;
		while (std::getline(in, line)) {
			if (!line.empty() && line.back() == '\r') line.pop_back();
			if (line == "QUIT") break;
			if (line == "NEW" || line.rfind("SCN\t", 0) == 0) {
				run.scn = line == "NEW" ? "live" : line.substr(4);
				run.fails = 0;
				run.ticks = 0;
				run.setup = -1;
				run.t0 = Clock::now();
				run.NewGame();
				started = true;
			} else if (!line.empty() && line != "END") {
				if (!started) {
					run.Error("no game: send NEW first");
				} else {
					run.Line(line);
				}
			}
			DrainLogs();
			std::printf("RUN ready\n");
			std::fflush(stdout);
		}
		TerminateProcess(GetCurrentProcess(), 0);
	}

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
