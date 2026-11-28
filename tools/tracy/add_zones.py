"""Add dsport's Tracy zones (area load, scripts, dialog) and MSVC build fixes to a copy of the GemRB source.

usage: add_zones.py <gemrb source copy>/gemrb    (idempotent; recipe: .okf/reference/tracy-profiling.md)
"""
import os, sys
root = sys.argv[1]  # .../src/gemrb
# (file, exact function-head line, zone lines inserted after the following "{")
spots = [
 ("core/Game.cpp", "int Game::LoadMap(const ResRef& resRef, bool loadscreen)", '\tTRACY(ZoneScoped);\n\tTRACY(ZoneText(resRef.c_str(), resRef.length()));'),
 ("core/Game.cpp", "void Game::UpdateScripts()", '\tTRACY(ZoneScoped);'),
 ("core/Map.cpp", "void Map::UpdateScripts()", '\tTRACY(ZoneScoped);'),
 ("core/Map.cpp", "void Map::DrawMap(const Region& viewport, FogRenderer& fogRenderer, uint32_t dFlags)", '\tTRACY(ZoneScoped);'),
 ("core/DialogHandler.cpp", "bool DialogHandler::InitDialog(Scriptable* spk, Scriptable* tgt, const ResRef& dialogRef, ieDword si)", '\tTRACY(ZoneScoped);'),
 ("core/GameScript/GameScript.cpp", "bool GameScript::Update(bool* continuing, bool* done)", '\tTRACY(ZoneScoped);'),
 ("core/GameScript/GameScript.cpp", "bool Condition::Evaluate(Scriptable* Sender) const", '\tTRACY(ZoneScoped);'),
 ("core/GameScript/GameScript.cpp", "int Trigger::Evaluate(Scriptable* Sender) const", '\tTRACY(ZoneScoped);\n\tTRACY(ZoneValue(triggerID));'),
 ("core/GameScript/GameScript.cpp", "int Response::Execute(Scriptable* Sender)", '\tTRACY(ZoneScoped);'),
 ("core/GameScript/GameScript.cpp", "void GameScript::ExecuteAction(Scriptable* Sender, Action* aC)", '\tTRACY(ZoneScoped);\n\tTRACY(ZoneValue(aC->actionID));'),
 ("plugins/AREImporter/AREImporter.cpp", "Map* AREImporter::GetMap(const ResRef& resRef, bool day_or_night)", '\tTRACY(ZoneScoped);'),
 ("plugins/AREImporter/AREImporter.cpp", "void AREImporter::GetTile(DataStream* str, Map* map) const", '\tTRACY(ZoneScoped);'),
 ("plugins/TISImporter/TISImporter.cpp", "Tile* TISImporter::GetTile(const std::vector<ieWord>& indexes,", '\tTRACY(ZoneScoped);'),
 # pass 2: where AREImporter::GetMap spends its time
 ("plugins/WEDImporter/WEDImporter.cpp", "TileMap* WEDImporter::GetTileMap(TileMap* tm) const", '\tTRACY(ZoneScoped);'),
 ("plugins/AREImporter/AREImporter.cpp", "static TileProps MakeTileProps(const TileMap* tm, const ResRef& wedref, bool day_or_night)", '\tTRACY(ZoneScoped);'),
 ("plugins/AREImporter/AREImporter.cpp", "void AREImporter::GetDoor(DataStream* str, int idx, Map* map, PluginHolder<TileMapMgr> tmm) const", '\tTRACY(ZoneScoped);'),
 ("plugins/AREImporter/AREImporter.cpp", "bool AREImporter::GetActor(DataStream* str, PluginHolder<ActorMgr> actorMgr, Map* map) const", '\tTRACY(ZoneScoped);'),
 ("plugins/AREImporter/AREImporter.cpp", "void AREImporter::GetAreaAnimation(DataStream* str, Map* map) const", '\tTRACY(ZoneScoped);'),
 ("core/Map.cpp", "Map::Map(TileMap* tm, TileProps props, Holder<Sprite2D> sm)", '\tTRACY(ZoneScoped);'),
]
for f, head, zone in spots:
    p = os.path.join(root, f)
    s = open(p, newline='').read()
    if zone.split('\n')[0] + '\n' in s[s.index(head):s.index(head) + 400].replace('\r\n', '\n'):
        continue  # already patched
    nl = '\r\n' if '\r\n' in s else '\n'
    i = s.index(head)
    j = s.index('{', i) + 1
    j = s.index('\n', j) + 1
    s = s[:j] + zone.replace('\n', nl) + nl + s[j:]
    open(p, 'w', newline='').write(s)
for plug in ("AREImporter", "TISImporter", "WEDImporter"):
    p = os.path.join(root, "plugins", plug, "CMakeLists.txt")
    s = open(p).read()
    if "Tracy" not in s:
        open(p, "a").write("IF(USE_TRACY)\n\tTARGET_LINK_LIBRARIES(%s Tracy)\nENDIF()\n" % plug)
# MSVC: a SHARED Tracy client exports nothing (no Tracy.lib) unless built with TRACY_EXPORTS;
# consumers then need TRACY_IMPORTS. INTERFACE hands that to every target linking Tracy.
p = os.path.join(root, "plugins", "Tracy", "CMakeLists.txt")
s = open(p).read()
if "TRACY_EXPORTS" not in s:
    s += ("IF(MSVC AND NOT STATIC_LINK)\n"
          "\tTARGET_COMPILE_DEFINITIONS(Tracy PRIVATE TRACY_EXPORTS INTERFACE TRACY_IMPORTS)\n"
          "\tTARGET_LINK_LIBRARIES(Tracy ws2_32 dbghelp)\n"
          "ENDIF()\n")
    open(p, "w").write(s)
# MSVC: TracyOpenGL.hpp is included before any GL declarations (glew comes later), so SDLVideo
# does not compile. Drop the GPU zones (CPU zones and FrameMark stay).
p = os.path.join(root, "plugins", "SDLVideo", "SDL20Video.cpp")
s = open(p, newline='').read()
for a, b in (("#include <tracy/TracyOpenGL.hpp>", "#include <tracy/Tracy.hpp>"),
             ("TRACY(TracyGpuContext);", "// TRACY(TracyGpuContext); (dsport: no GPU zones on MSVC)"),
             ("TRACY(TracyGpuCollect);", "// TRACY(TracyGpuCollect);")):
    if a in s and b not in s:
        s = s.replace(a, b)
open(p, 'w', newline='').write(s)
print("ok")
# pass 2b: sequential phase zones inside AREImporter::GetMap (Tracy C API, so one zone can end where
# the next begins): one before each 'Log(DEBUG, "AREImporter", "Loading ...")' line, plus the WED,
# minimap and Map-constructor steps at the top; the last one ends before 'return map;'.
import re
p = os.path.join(root, "plugins", "AREImporter", "AREImporter.cpp")
s = open(p, newline='').read()
if "DS_PHASE" not in s:
    nl = '\r\n' if '\r\n' in s else '\n'
    hdr = ('#ifdef TRACY_ENABLE' + nl + '#include <tracy/TracyC.h>' + nl +
           '#define DS_PHASE(n) do { if (dsOn) TracyCZoneEnd(dsCtx); TracyCZoneN(dsTmp, n, 1); dsCtx = dsTmp; dsOn = 1; } while (0)' + nl +
           '#define DS_PHASE_END() do { if (dsOn) TracyCZoneEnd(dsCtx); dsOn = 0; } while (0)' + nl +
           '#else' + nl + '#define DS_PHASE(n)' + nl + '#define DS_PHASE_END()' + nl + '#endif' + nl)
    i = s.index('Map* AREImporter::GetMap(const ResRef& resRef, bool day_or_night)')
    j = s.index(nl + '}' + nl, i)
    body = s[i:j]
    body = body.replace('\tTRACY(ZoneScoped);' + nl, '\tTRACY(ZoneScoped);' + nl +
                        '#ifdef TRACY_ENABLE' + nl + '\tTracyCZoneCtx dsCtx {}; int dsOn = 0;' + nl + '#endif' + nl, 1)
    for anchor, name in (('\tPluginHolder<TileMapMgr> tmm', 'wed'), ('\tResourceHolder<ImageMgr> sm', 'minimap'),
                         ('\ttry {', 'new Map')):
        body = body.replace(anchor, '\tDS_PHASE("' + name + '");' + nl + anchor, 1)
    body = re.sub(r'(\tLog\(DEBUG, "AREImporter", "(Loading [^"]+)"\);)', lambda m: '\tDS_PHASE("' + m.group(2) + '");' + nl + m.group(1), body)
    body = body.replace('\treturn map;', '\tDS_PHASE_END();' + nl + '\treturn map;')
    s = s[:i] + hdr + body + s[j:]
    open(p, 'w', newline='').write(s)
print("phases ok")
# pass 2c: split the "new Map" phase
s = open(p, newline='').read()
if 'DS_PHASE("area script")' not in s:
    nl = '\r\n' if '\r\n' in s else '\n'
    for anchor, name in (('\tif (core->config.SaveAsOriginal) {' + nl + '\t\tmap->version = bigheader;', 'map fields'),
                         ('\tmap->SetScriptName(resRef);', 'master area + track'),
                         ('\t//if the Script field is empty, the area name', 'area script')):
        i = s.index(anchor, s.index('DS_PHASE("new Map")'))
        s = s[:i] + '\tDS_PHASE("' + name + '");' + nl + s[i:]
    open(p, 'w', newline='').write(s)
print("phases 2c ok")
