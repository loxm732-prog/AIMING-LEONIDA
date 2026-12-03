@echo off
setlocal enabledelayedexpansion
title AIMING-LEONIDA  -  GTA VI on PC (Darner engine, Series S + FSR 3 + frame generation)
set "HERE=%~dp0"
set "PATHFILE=%HERE%game-path.txt"
set "GAME="

rem ---- remember the game path between runs ----------------------------------
if exist "%PATHFILE%" set /p GAME=<"%PATHFILE%"

if not "!GAME!"=="" if exist "!GAME!" goto run

:ask
echo.
echo   ============================================================
echo    AIMING-LEONIDA - first run
echo   ============================================================
echo.
echo    Drag the game's main program onto this window and press Enter.
echo    It is called:  game_scarlett_master.exe
echo    (in your own copy of the game folder)
echo.
echo    Tip: right-drag the file into this black window to paste its path.
echo.
set /p GAME=
set GAME=!GAME:"=!
if not exist "!GAME!" (
  echo.
  echo   That path does not exist. Try again.
  echo.
  pause
  goto ask
)
echo !GAME!>"%PATHFILE%"
echo   Saved for next time: %PATHFILE%
echo.

:run
for %%F in ("!GAME!") do set "GAMEDIR=%%~dpF"

rem ---- nothing of ours on C: -------------------------------------------------
set "DARNER_HOME=%HERE%home"
set "DARNER_CACHE_DIR=%HERE%cache"
set "DARNER_DATA_DIR=%HERE%data"
set "DARNER_GAME_DIR=%GAMEDIR%"
set "DARNER_FIDELITYFX_DIR=%HERE%fidelityfx-2.4.0"
set "DARNER_MNK_BINDINGS=%HERE%bindings.ini"

if not exist "%HERE%darner.exe"        ( echo   [X] darner.exe is missing from %HERE% & pause & exit /b 1 )
if not exist "%HERE%fidelityfx-2.4.0\amd_fidelityfx_framegeneration_dx12.dll" (
  echo   [X] the FidelityFX DLLs are missing from %HERE%fidelityfx-2.4.0 & pause & exit /b 1 )

echo.
echo   A I M I N G - L E O N I D A
echo   ------------------------------------------------------------
echo   Console    : Series S  (1280x720 rendered, 1920x1080 shown)
echo   Upscaling  : PC FidelityFX FSR 3.1, quality
echo   Frame gen  : FSR 3, 2x
echo   Geometry   : LOD 0.35 = 382 m, shadow map 512 / 3 cascades
echo   Mouse      : native 1:1 camera
echo   Keys       : bindings.ini next to this file
echo.
echo   In game:  F1 menu  /  F3 stats  /  F2 lock the mouse
echo   First start after a fresh copy of the files takes 2-3 minutes.
echo.
echo   Game: !GAME!
echo.

rem ---- close anything that holds the card -----------------------------------
tasklist /fi "imagename eq darner.exe" 2>nul | find /i "darner.exe" >nul && (
  echo   [X] darner.exe is already running. Close it first - one instance only.
  pause
  exit /b 1
)

"%HERE%darner.exe" play "!GAME!" --series-s --dlss off --fps 30 --framegen 2 --fg-type fsr ^
  --set DARNER_MNK=1 ^
  --set DARNER_NATIVE_MOUSE=1 ^
  --set DARNER_BINDINGS_ONLY=1 ^
  --set DARNER_MNK_BINDINGS="%DARNER_MNK_BINDINGS%" ^
  --set DARNER_LOD_SCALE=0.35 ^
  --set DARNER_SMALL_CULL=2.5 ^
  --set DARNER_VEHICLE_LOD_BIAS=0.5 ^
  --set DARNER_LOW_SHADOWS=512 ^
  --set DARNER_SHADOW_CASCADES=3

if errorlevel 1 (
  echo.
  echo   The game ended with an error. Newest log:
  dir /b /o-d "%HERE%home\logs\darner-play-*.log" 2>nul | findstr /n "^" | findstr "^1:"
  echo.
  pause
)
exit /b 0
