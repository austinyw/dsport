# Builds logic_poc against an existing GemRB build (task gemrb-library-logic-runner). Configure with
#   -DGEMRB_SRC=<GemRB source tree> -DGEMRB_BUILD=<its gemrb_build.py build dir> -DVCPKG_INC=<vcpkg include dir>
# (tools/lib_ticks.py passes the ship tree's). Flags as gemrb.vcxproj, the engine's own exe.
cmake_minimum_required(VERSION 3.20)
project(lib_ticks CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(logic_poc logic_poc.cpp)
target_include_directories(logic_poc PRIVATE
	${GEMRB_BUILD} ${GEMRB_SRC}/gemrb/includes ${GEMRB_SRC}/gemrb/core ${GEMRB_SRC}/platforms/Windows
	${GEMRB_BUILD}/gemrb/includes ${VCPKG_INC} ${GEMRB_SRC}/includes/fmt)
target_compile_definitions(logic_poc PRIVATE FMT_HEADER_ONLY FMT_EXCEPTIONS=0 FMT_UNICODE=1 _USE_MATH_DEFINES
	HAVE_CONFIG_H _CRT_NONSTDC_NO_DEPRECATE=1 USE_OPENGL_API)
target_compile_options(logic_poc PRIVATE /utf-8)
target_link_libraries(logic_poc PRIVATE ${GEMRB_BUILD}/gemrb/core/RelWithDebInfo/gemrb_core.lib)
