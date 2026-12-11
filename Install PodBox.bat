@echo off
rem Puts a PodBox build on the iPod: see Install PodBox.ps1. Double-click it,
rem or give the build:  "Install PodBox.bat" C:\path\to\podbox-....zip
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install PodBox.ps1" %*
