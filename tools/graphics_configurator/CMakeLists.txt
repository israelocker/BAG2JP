cmake_minimum_required(VERSION 3.20)
project(BAG2JP_Config LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")

add_library(configurator_core STATIC
    src/presets.cpp
    src/vulkan_probe.cpp
    src/hardware_probe.cpp
    src/autotune_rules.cpp
    src/config_store.cpp
)
target_include_directories(configurator_core PUBLIC src)
target_compile_definitions(configurator_core PRIVATE UNICODE _UNICODE NOMINMAX WIN32_LEAN_AND_MEAN)

add_executable(configurator_tests
    tests/test_configurator_core.cpp
)
target_link_libraries(configurator_tests PRIVATE configurator_core)

if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/third_party/webview2/include/WebView2.h")
    add_executable(BAG2JP_Config WIN32
        src/main_win32.cpp
        src/webview_host.cpp
        resources/app.rc
    )
    target_include_directories(BAG2JP_Config PRIVATE
        src
        third_party/webview2/include
    )
    target_link_libraries(BAG2JP_Config PRIVATE
        configurator_core
        "${CMAKE_CURRENT_SOURCE_DIR}/third_party/webview2/lib/x64/WebView2LoaderStatic.lib"
        dwmapi.lib
        ole32.lib
        shell32.lib
        shlwapi.lib
        user32.lib
        gdi32.lib
        advapi32.lib
    )
    target_compile_definitions(BAG2JP_Config PRIVATE UNICODE _UNICODE NOMINMAX WIN32_LEAN_AND_MEAN)
endif()
