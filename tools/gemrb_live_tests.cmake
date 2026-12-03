# Injected by tools/gemrb_build.py as CMAKE_PROJECT_INCLUDE (local builds only, never upstream).
# The live-game test files (Test_Map.cpp, Test_Movement.cpp, Test_SaveGame.cpp, ...) are wrapped in
# `#if defined(USE_OPENGL_BACKEND) || (!defined(__APPLE__) && !defined(WIN32))`, but upstream only sets
# USE_OPENGL_BACKEND as a PRIVATE definition of SDLVideo, so on Windows they are compiled out of
# Test_gemrb_core even with OPENGL_BACKEND=OpenGL. Add it to Test_gemrb_core alone, once every
# directory is processed, so no other target is rebuilt.
include_guard(GLOBAL)

function(dsport_live_tests)
	if(TARGET Test_gemrb_core AND OPENGL_BACKEND)
		target_compile_definitions(Test_gemrb_core PRIVATE USE_OPENGL_BACKEND)
	endif()
endfunction()

cmake_language(DEFER DIRECTORY "${CMAKE_SOURCE_DIR}" CALL dsport_live_tests)
