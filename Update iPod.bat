@echo off
chcp 65001 >nul
title Update iPod
rem Updates the iPod in one go: the notes wiki (notes_wiki.py), artist photos,
rem the iPod's database and art cache, and, when the settings file says so, a
rem read-only disk check. It finds the iPod by itself; see README.md.
rem Double-click it, or put a shortcut to it on the desktop.
rem "Update iPod.bat" library  does only the iPod's database, art cache and
rem sound analysis (Install PodBox.ps1 runs it so after a new build).
cd /d "%~dp0"
set "PYTHONIOENCODING=utf-8"
rem A full log of the run, every step, in this folder (run_log.py); the one
rem before is kept as "Update iPod log (previous).txt"
set "PODBOX_RUN_LOG=%~dp0Update iPod log.txt"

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

rem Shows the title, checks the Python packages and finds the iPod
set "IPOD="
set "MUSIC="
set "CHECKDISK=no"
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

if /i not "%~1"=="library" goto :full
set "WIKIRESULT=skipped - database, art cache and sound analysis only"
set "PHOTORESULT=%WIKIRESULT%"
set "COVERRESULT=%WIKIRESULT%"
goto :library
:full
python notes_wiki.py
if errorlevel 1 (set "WIKIRESULT=FAILED - see messages above") else (set "WIKIRESULT=done")

rem Marks this music as done, so the next PodBox install doesn't redo it
if exist "%IPOD%\Artwork\" type nul > "%IPOD%\Artwork\.liner-notes-last-run"

echo.
echo %HEAD%▸ Artist photos%OFF%
call :log "▸ Artist photos"
echo %DIM%  · Artists showing an album cover are searched for again, and keep the cover%OFF%
echo %DIM%    if none is found. Press Ctrl+C at any time to stop.%OFF%
python run_log.py liner\art_fetch.py artist "%MUSIC%" --retry-not-found --quiet-skips
if errorlevel 1 (set "PHOTORESULT=FAILED - see messages above") else (set "PHOTORESULT=done")

echo.
echo %HEAD%▸ Album covers where no photo was found%OFF%
call :log "▸ Album covers where no photo was found"
python run_log.py liner\artist_fallback.py "%MUSIC%"
if errorlevel 1 (set "COVERRESULT=FAILED - see messages above") else (set "COVERRESULT=done")

rem The database and art cache are read from the music, the pictures and the
rem PodBox build. When none of those has changed since both last succeeded,
rem there's nothing for either to do, and checking takes a second or two
rem instead of a minute and a half. A missing database is always rebuilt.
rem Everything PodBox's tools can do here is done here, so the iPod has
rem nothing of it to do itself after it's unplugged.
:library
set "SOUNDRESULT=skipped - Playlist Engine is off on the iPod"
echo.
echo %HEAD%▸ Database and art cache%OFF%
call :log "▸ Database and art cache"
set "TOOLS=%IPOD%\.rockbox\tools"
set "SAME="
set "REBUILD="
rem A changed track leaves its old entry in the database, marked as gone:
rem once those are more than a tenth, the database is rebuilt instead, which
rem keeps play counts, ratings and resume points
if exist "%IPOD%\.rockbox\library\database\database_idx.tcd" (
    python run_log.py database_check.py %IPOD%\
    if errorlevel 1 if not errorlevel 2 set "REBUILD=1"
)
if defined REBUILD goto :library_update
if exist "%IPOD%\.rockbox\library\database\database_idx.tcd" (
    python run_log.py liner\library_state.py check %IPOD%\ && set "SAME=1"
)
if defined SAME (
    set "DBRESULT=skipped - nothing changed since the last update"
    set "ARTRESULT=skipped - nothing changed since the last update"
    set "SOUNDRESULT=skipped - nothing changed since the last update"
    echo %OK%  ✓%OFF% Already up to date: skipped
    goto :library_done
)
:library_update
if defined REBUILD goto :library_rebuild
echo %DIM%  · Updating the music database%OFF%
call :log "database_pb.exe started (its own messages show only on screen)"
"%TOOLS%\database_pb.exe" %IPOD%\
if errorlevel 1 (set "DBRESULT=FAILED - see messages above") else (set "DBRESULT=done")
goto :library_db_done
:library_rebuild
echo %DIM%  · Rebuilding the music database, to clear its old entries%OFF%
call :log "database_pb.exe --rebuild started (its own messages show only on screen)"
"%TOOLS%\database_pb.exe" --rebuild %IPOD%\
if errorlevel 1 (set "DBRESULT=FAILED - see messages above") else (set "DBRESULT=done - rebuilt to clear old entries")
:library_db_done
call :log "database_pb.exe: %DBRESULT%"
echo %DIM%  · Updating the art cache%OFF%
call :log "artcache_pb.exe started (its own messages show only on screen)"
"%TOOLS%\artcache_pb.exe" %IPOD%\
if errorlevel 1 (set "ARTRESULT=FAILED - see messages above") else (set "ARTRESULT=done")
call :log "artcache_pb.exe: %ARTRESULT%"
rem The sound analysis Play Similar and the playlist engine use: only tracks
rem not yet measured, about a hundred times faster than the iPod measures them
findstr /b /i /c:"playlist engine: on" "%IPOD%\.rockbox\config.cfg" >nul 2>&1
if errorlevel 1 goto :sound_done
echo %DIM%  · Measuring new music for the sound analysis%OFF%
call :log "soundscan.exe started (its own messages show only on screen)"
"%TOOLS%\soundscan.exe" %IPOD%\
if errorlevel 1 (set "SOUNDRESULT=FAILED - see messages above") else (set "SOUNDRESULT=done")
call :log "soundscan.exe: %SOUNDRESULT%"
:sound_done
if "%DBRESULT:~0,4%%ARTRESULT%"=="donedone" python run_log.py liner\library_state.py save %IPOD%\
:library_done

rem The read-only disk check comes last: after chkdsk, Windows reads the iPod's
rem folders afresh, which makes any step after it slower. chkdsk's own messages
rem show while it works; a question it asks, even read only ("Convert lost
rem chains to files?"), is answered N: read only, the answer changes nothing.
set "DISKRESULT=skipped - check disk = no in Notes Wiki settings.txt"
if /i not "%CHECKDISK%"=="yes" goto :disk_done
rem The PodBox install script checks the disk just before running this
set "DISKRESULT=skipped - checked before the PodBox install"
if defined PODBOX_DISK_CHECKED goto :disk_done
echo.
echo %HEAD%▸ Checking the iPod's disk, read only%OFF%
call :log "▸ Checking the iPod's disk, read only (chkdsk's own messages show only on screen)"
echo %DIM%  · On a full iPod this can take 10 minutes or more; chkdsk's own messages show%OFF%
echo %DIM%    below. It changes nothing, so Ctrl+C is safe.%OFF%
echo %DIM%  · Windows will say "Access is denied" and that the volume is in use: that's%OFF%
echo %DIM%    normal. The check only reads the iPod, which it can do while it's in use.%OFF%
echo N| chkdsk %IPOD%
if errorlevel 3 (
    set "DISKRESULT=FAILED - errors found, see below"
    goto :disk_done
)
set "DISKRESULT=done - no problems found"
echo %OK%  ✓%OFF% Disk OK
:disk_done

echo.
echo %HEAD%▸ Update iPod finished%OFF%
call :log "▸ Update iPod finished"
call :result "Notes wiki        " "%WIKIRESULT%"
call :result "Artist photos     " "%PHOTORESULT%"
call :result "Album covers      " "%COVERRESULT%"
call :result "Database update   " "%DBRESULT%"
call :result "Art cache update  " "%ARTRESULT%"
call :result "Sound analysis    " "%SOUNDRESULT%"
call :result "Disk check        " "%DISKRESULT%"
echo %DIM%  · Artists without a photo are listed in "Artists using album cover.txt"%OFF%
echo %DIM%    and "Artists without photos.txt", in %~dp0liner%OFF%
if "%DBRESULT:~0,6%"=="FAILED" goto :library_failed
if "%ARTRESULT:~0,6%"=="FAILED" goto :library_failed
goto :library_note_done
:library_failed
echo %DIM%  · To update the database or art cache on the iPod instead: Settings ^> General%OFF%
echo %DIM%    Settings ^> System ^> Library Maintenance%OFF%
:library_note_done
if "%DISKRESULT:~0,6%"=="FAILED" (
    echo.
    echo %BAD%  x The disk check found errors on the iPod, or couldn't run. Repair it%OFF%
    echo %BAD%    before writing anything else to it:%OFF%
    echo     close any programs and File Explorer windows using the iPod, open
    echo     PowerShell as administrator and run:  echo N ^| chkdsk %IPOD% /f /x
    echo.
    pause
    exit /b 1
)
echo %DIM%  · A full log of this run is in "Update iPod log.txt", in %~dp0%OFF%
echo %DIM%  · Eject the iPod in File Explorer before unplugging it.%OFF%
echo.
pause
exit /b 0

rem One line of the summary: a green tick when done, grey when left out, red when it failed
:result
set "WHAT=%~2"
call :log "%~1 %~2"
if "%WHAT:~0,4%"=="done" (
    echo %OK%  ✓%OFF% %~1 %OK%%~2%OFF%
) else if "%WHAT:~0,6%"=="FAILED" (
    echo %BAD%  x%OFF% %~1 %BAD%%~2%OFF%
) else (
    echo %DIM%  · %~1 %~2%OFF%
)
exit /b 0

rem One line in the run's log, with the time
:log
if defined PODBOX_RUN_LOG >>"%PODBOX_RUN_LOG%" echo %TIME:~0,8%  %~1
exit /b 0
