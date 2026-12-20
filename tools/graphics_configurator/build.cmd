@echo off
setlocal
set "MSVC=C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.44.35207"
set "WKITS=C:\Program Files (x86)\Windows Kits\10"
set "WVER=10.0.26100.0"
set "PATH=%MSVC%\bin\Hostx64\x64;%WKITS%\bin\%WVER%\x64;%PATH%"
set "INCLUDE=%MSVC%\include;%WKITS%\Include\%WVER%\ucrt;%WKITS%\Include\%WVER%\um;%WKITS%\Include\%WVER%\shared;%WKITS%\Include\%WVER%\winrt"
set "LIB=%MSVC%\lib\x64;%WKITS%\Lib\%WVER%\ucrt\x64;%WKITS%\Lib\%WVER%\um\x64"

set "ROOT=%~dp0"
set "BUILD=%ROOT%build"
if not exist "%BUILD%" mkdir "%BUILD%"

if "%~1"=="tests" goto build_tests
if "%~1"=="app" goto build_app
goto build_tests

:build_tests
echo [BUILD] Compiling configurator_tests.exe...
cl /nologo /std:c++20 /EHsc /O2 /MT /W3 /utf-8 ^
   /DUNICODE /D_UNICODE /DNOMINMAX /DWIN32_LEAN_AND_MEAN ^
   /Fo"%BUILD%\\" /Fe"%BUILD%\configurator_tests.exe" ^
   "%ROOT%src\presets.cpp" ^
   "%ROOT%src\vulkan_probe.cpp" ^
   "%ROOT%src\hardware_probe.cpp" ^
   "%ROOT%src\autotune_rules.cpp" ^
   "%ROOT%src\config_store.cpp" ^
   "%ROOT%tests\test_configurator_core.cpp" ^
   user32.lib advapi32.lib
if errorlevel 1 exit /b 1
echo [RUN] Executing configurator_tests.exe...
"%BUILD%\configurator_tests.exe"
exit /b %errorlevel%

:build_app
echo [BUILD] Compiling resources/app.rc...
rc /nologo /fo "%BUILD%\app.res" "%ROOT%resources\app.rc"
if errorlevel 1 exit /b 1

echo [BUILD] Compiling BAG2JP_Config.exe (Release x64 /MT)...
cl /nologo /std:c++20 /EHsc /O2 /MT /W3 /utf-8 ^
   /DUNICODE /D_UNICODE /DNOMINMAX /DWIN32_LEAN_AND_MEAN ^
   /I"%ROOT%src" /I"%ROOT%third_party\webview2\include" ^
   /Fo"%BUILD%\\" /Fe"%BUILD%\BAG2JP_Config.exe" ^
   "%ROOT%src\presets.cpp" ^
   "%ROOT%src\vulkan_probe.cpp" ^
   "%ROOT%src\hardware_probe.cpp" ^
   "%ROOT%src\autotune_rules.cpp" ^
   "%ROOT%src\config_store.cpp" ^
   "%ROOT%src\webview_host.cpp" ^
   "%ROOT%src\main_win32.cpp" ^
   "%BUILD%\app.res" ^
   /link /SUBSYSTEM:WINDOWS ^
   "%ROOT%third_party\webview2\lib\x64\WebView2LoaderStatic.lib" ^
   dwmapi.lib ole32.lib shell32.lib shlwapi.lib user32.lib gdi32.lib advapi32.lib version.lib
if errorlevel 1 exit /b 1
echo [OK] Built %BUILD%\BAG2JP_Config.exe
exit /b 0
