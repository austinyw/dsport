#!/bin/bash
# DS port: build our `ship` GemRB on a Mac, as a test GemRB for that Mac only (task mac-gemrb-ship-build).
# Never distributed (players run a released GemRB); it stands in for the macOS 0.9.6 release until there is one.
#
# Made by tools/release/mac_ship_kit.py, which puts this script next to gemrb-ship.tar.gz (`git archive` of
# the clone's `ship` branch; the repo has no remote to clone from). On the Mac, from that folder:
#     bash mac_build_gemrb.sh
# Writes mac_build.log here: bring it back. Prints the GemRB.app path to pass to `install.py --gemrb`.
#
# Steps follow GemRB's macOS CI job (.github/workflows/builder.yml `macos`): Homebrew formulas, CMake with
# CMAKE_FIND_FRAMEWORK=LAST, OpenAL enabled for music and SDLAudio available. The bundle is used
# from the build tree (build/gemrb/GemRB.app): on Apple, CMake copies GUIScripts, override, unhardcoded and
# demo into Contents/Resources and builds the plugins into Contents/PlugIns, so no `make install`.
cd "$(dirname "$0")" || exit 1
HERE=$(pwd)
exec > >(tee mac_build.log) 2>&1
set -uo pipefail
fail() { echo "FAILED: $*"; echo "bring back mac_build.log"; exit 1; }

echo "== system"
sw_vers; uname -m
xcode-select -p || fail "no Xcode command line tools: run  xcode-select --install  then this script again"
command -v brew || fail "Homebrew missing: install it from https://brew.sh, then run this again"
[ -f gemrb-ship.tar.gz ] || fail "gemrb-ship.tar.gz is not next to this script (make the kit with mac_ship_kit.py)"
read -r ref sha subject < SHIP_COMMIT || fail "missing SHIP_COMMIT"
[[ "$sha" =~ ^[0-9a-f]{40}$ ]] || fail "invalid SHIP_COMMIT"
cat SHIP_COMMIT
NIB="$HOME/Library/Application Support/dsport/gemrb/0.9.5/Contents/Resources/GemRB.nib"
[ -e "$NIB" ] || fail "need the official 0.9.5 app's $NIB (building without Xcode)"

echo "== Homebrew formulas"
# CI list (sccache, googletest only serve CI) plus cmake, python (GUIScript engine) and freetype (TTFImporter).
FORMULAS="cmake sdl2 sdl2_mixer openal-soft libpng libvorbis freetype python"
for f in $FORMULAS; do brew list "$f" >/dev/null 2>&1 || brew install "$f" || fail "brew install $f"; done
BREW=$(brew --prefix)

echo "== source"
rm -rf gemrb-ship
tar -xzf gemrb-ship.tar.gz || fail "unpacking gemrb-ship.tar.gz"
if grep -Fxq '66c8970f4.patch' SHIP_COMMIT; then
	patch -p1 -d gemrb-ship < 66c8970f4.patch || fail "applying upstream Darwin visibility fix"
fi

echo "== configure"
mkdir -p gemrb-ship/build
cmake -S gemrb-ship -B gemrb-ship/build \
	-DCMAKE_BUILD_TYPE=Release \
	-DCMAKE_PREFIX_PATH="$BREW" \
	-DCMAKE_FIND_FRAMEWORK=LAST \
	-DPython_FIND_FRAMEWORK=LAST \
	-DUSE_OPENAL=on \
	-DIBTOOL=/usr/bin/true \
	-DCMAKE_INSTALL_NAME_TOOL=/usr/bin/true \
	-DUSE_LIBVLC=OFF \
	-DUSE_TESTS=off || fail "cmake configure"
grep -E '^(Python_EXECUTABLE|Python_LIBRARY|SDL2_LIBDIR|SDL_MIXER_LIBRARIES)' gemrb-ship/build/CMakeCache.txt

echo "== build"
# Plugins link against the executable. Never run install_name_tool on Homebrew's signed SDL2.
cmake --build gemrb-ship/build --target gemrb -j "$(sysctl -n hw.ncpu)" || fail "build (gemrb)"
cmake --build gemrb-ship/build -j "$(sysctl -n hw.ncpu)" || fail "build"

APP="$HERE/gemrb-ship/build/gemrb/GemRB.app"
[ -x "$APP/Contents/MacOS/GemRB" ] || fail "no $APP/Contents/MacOS/GemRB"
rm -rf "$APP/Contents/Resources/GemRB.nib" || fail "removing placeholder nib"
cp -R "$NIB" "$APP/Contents/Resources/" || fail "copying GemRB.nib"
printf '%s\n' "$sha" > "$APP/SOURCE.txt" || fail "writing SOURCE.txt"

echo "== bundle contents"
ls "$APP/Contents/PlugIns" "$APP/Contents/Resources" "$APP/Contents/Frameworks"
BAD=0
for need in PlugIns/GUIScript.so PlugIns/SDLAudio.so Resources/GUIScripts Resources/demo/dialog.tlk Resources/override Resources/unhardcoded; do
	[ -e "$APP/Contents/$need" ] || { echo "MISSING: Contents/$need"; BAD=1; }
done

echo "== linked libraries (every absolute path must exist)"
for bin in "$APP/Contents/MacOS/GemRB" "$APP"/Contents/Frameworks/*.dylib "$APP"/Contents/PlugIns/*.so; do
	[ -e "$bin" ] || continue
	otool -L "$bin" | tail -n +2 | awk '{print $1}' | while read -r lib; do
		case "$lib" in /System/*|/usr/lib/*|@*) continue;; esac
		[ -e "$lib" ] || echo "MISSING LIB: $(basename "$bin") -> $lib"
	done
done | tee missing_libs.txt
[ -s missing_libs.txt ] && BAD=1
echo "minos of GemRB:"; otool -l "$APP/Contents/MacOS/GemRB" | grep -A3 LC_BUILD_VERSION | grep minos

echo "== smoke run: the demo, 20 s (a GemRB window opens and closes by itself)"
SMOKE="$HERE/smoke"; rm -rf "$SMOKE"; mkdir -p "$SMOKE/cache"
cat > "$SMOKE/smoke.cfg" <<EOF
GameType=demo
GamePath=$APP/Contents/Resources/demo
GemRBPath=$APP/Contents/Resources
PluginsPath=$APP/Contents/PlugIns
CachePath=$SMOKE/cache
AudioDriver=SDLAudio
Fullscreen=0
Width=800
Height=600
EOF
"$APP/Contents/MacOS/GemRB" -c "$SMOKE/smoke.cfg" > "$SMOKE/gemrb.log" 2>&1 &
PID=$!
sleep 20
kill -0 "$PID" 2>/dev/null || { echo "SMOKE: demo exited early"; BAD=1; }
kill "$PID" 2>/dev/null; sleep 1; kill -9 "$PID" 2>/dev/null
cat "$SMOKE/gemrb.log"
if grep -Eq 'Cannot Load|Missing GUI Script Engine|Library not loaded|Unable to initialize core' "$SMOKE/gemrb.log"; then
	echo "SMOKE: errors above"; BAD=1
else
	grep -Eq 'GUIScript|Python' "$SMOKE/gemrb.log" && echo "SMOKE: no load errors" || echo "SMOKE: log has no GUIScript line (check it)"
fi

echo "== result"
if [ "$BAD" = 0 ]; then echo "OK: ship GemRB built"; else echo "PROBLEMS above (bring back mac_build.log)"; fi
echo "GEMRB_APP=$APP"
echo "install with:  python3 <dsport>/tools/install.py --gemrb \"$APP\" ..."
echo "bring back mac_build.log"
exit "$BAD"
