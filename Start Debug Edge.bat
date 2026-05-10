@echo off
setlocal enabledelayedexpansion

echo ===================================================
echo   FORCE KILLING EXISTING EDGE PROCESSES...
echo ===================================================
taskkill /F /IM msedge.exe 2>nul

echo.
echo ===================================================
echo   LOCATING MICROSOFT EDGE EXECUTABLE...
echo ===================================================

set "EDGE_PATH="

:: Path 1: Standard x86 Program Files
if exist "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" (
    set "EDGE_PATH=C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
)

:: Path 2: Standard x64 Program Files (Fallback)
if not defined EDGE_PATH (
    if exist "C:\Program Files\Microsoft\Edge\Application\msedge.exe" (
        set "EDGE_PATH=C:\Program Files\Microsoft\Edge\Application\msedge.exe"
    )
)

:: Path 3: User AppData (Fallback)
if not defined EDGE_PATH (
    if exist "%LocalAppData%\Microsoft\Edge\Application\msedge.exe" (
        set "EDGE_PATH=%LocalAppData%\Microsoft\Edge\Application\msedge.exe"
    )
)

if not defined EDGE_PATH (
    echo [ERROR] Microsoft Edge could not be located in standard paths!
    echo Attempting shell start as a final fallback...
    start msedge.exe --remote-debugging-port=9999 --user-data-dir="C:\temp\edge-profile"
) else (
    echo [FOUND] Edge located at: "!EDGE_PATH!"
    echo Starting Edge on unblocked port 9999...
    start "" "!EDGE_PATH!" --remote-debugging-port=9999 --user-data-dir="C:\temp\edge-profile"
)

echo.
echo Microsoft Edge has been started successfully!
echo Please navigate to http://127.0.0.1:9999/json to verify, log in to eFiling, and run your scripts.
echo.
pause
