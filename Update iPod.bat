@echo off
chcp 65001 >nul
title Update iPod
rem Updates the iPod in one go: the notes wiki (notes_wiki.py, in this folder),
rem then iPod Liner Notes (artist photos, the iPod's database and art cache).
rem It finds the iPod by itself; see README.md. Double-click it, or put a
rem shortcut to it on the desktop.
cd /d "%~dp0"
set "PYTHONIOENCODING=utf-8"

rem Colours, as the notes wiki shows them
for /f %%E in ('echo prompt $E^| cmd') do set "ESC=%%E"
set "HEAD=%ESC%[1;38;2;255;140;40m"
set "OK=%ESC%[32m"
set "DIM=%ESC%[90m"
set "BAD=%ESC%[38;2;240;70;70m"
set "OFF=%ESC%[0m"

where python >nul 2>&1
if errorlevel 1 (
    echo %BAD%  x Python isn't installed, or Windows can't find it.%OFF%
    echo     Install Python 3 from python.org, ticking "Add python.exe to PATH",
    echo     then run this again.
    echo.
    pause
    exit /b 1
)

rem Shows the title, checks the Python packages, finds the iPod and iPod
rem Liner Notes (asking once for anything it can't find)
set "IPOD="
set "LINER="
python update_ipod.py "%TEMP%\update-ipod.txt"
if errorlevel 1 (
    echo.
    echo %DIM%  · Nothing has been changed on the iPod.%OFF%
    echo.
    pause
    exit /b 1
)
for /f "usebackq tokens=1,* delims==" %%A in ("%TEMP%\update-ipod.txt") do set "%%A=%%B"
del "%TEMP%\update-ipod.txt" >nul 2>&1
rem Every step below uses this drive, whatever each tool's own settings say
set "PODBOX_IPOD=%IPOD%"

python notes_wiki.py
if errorlevel 1 (set "WIKIRESULT=FAILED - see messages above") else (set "WIKIRESULT=done")

set "LINERRESULT=left out - see ipod liner notes folder in Notes Wiki settings.txt"
if not defined LINER goto :finish
rem Marks this music as done, so the next PodBox install doesn't redo it
if exist "%IPOD%\Artwork\" type nul > "%IPOD%\Artwork\.liner-notes-last-run"
pushd "%LINER%"
call "iPod Liner Notes.bat"
if errorlevel 1 (set "LINERRESULT=FAILED - see messages above") else (set "LINERRESULT=done")
popd

:finish
echo.
echo %HEAD%▸ Update iPod finished%OFF%
call :result "Notes wiki                     " "%WIKIRESULT%"
call :result "Photos, database and art cache " "%LINERRESULT%"
echo %DIM%  · Eject the iPod in File Explorer before unplugging it.%OFF%
echo.
pause
exit /b 0

rem One line of the summary: a green tick when done, grey when left out, red when it failed
:result
set "WHAT=%~2"
if "%WHAT:~0,4%"=="done" (
    echo %OK%  ✓%OFF% %~1 %OK%%~2%OFF%
) else if "%WHAT:~0,6%"=="FAILED" (
    echo %BAD%  x%OFF% %~1 %BAD%%~2%OFF%
) else (
    echo %DIM%  · %~1 %~2%OFF%
)
exit /b 0
