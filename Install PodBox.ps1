# Install PodBox.ps1 -- puts a PodBox build on the iPod, then does on this PC
# everything the iPod would otherwise do for itself afterwards.
#
#   Install PodBox.bat [zip]       (or double-click it)
#
# [zip] is a PodBox build (a podbox-*.zip with its desktop tools). Left out,
# the newest one in Downloads, Documents\Claude\podbox-artist-bio or this
# folder is used. The version it expects is read from the zip itself.
#
# In order: a read-only disk check (with check disk = yes in the settings), the
# build unzipped onto the iPod and its version checked, the database checked
# and rebuilt on this PC if a save was left half done, then Update iPod.bat:
# all of it when there's new music, the database was rebuilt or
# refresh after podbox install = yes; otherwise only its database, art cache
# and sound analysis steps, with the new build's tools.

param([string]$Zip)

$ErrorActionPreference = "Stop"
$here = $PSScriptRoot
$conf = Join-Path $here "Notes Wiki settings.txt"

# Stops with the window kept open, so a double-clicked run can be read
function Finish($code) {
    Write-Host ""
    Read-Host "Press Enter to close" | Out-Null
    exit $code
}

# ---- the build --------------------------------------------------------------

if (-not $Zip) {
    $places = @((Join-Path $env:USERPROFILE "Downloads"),
                (Join-Path $env:USERPROFILE "Documents\Claude\podbox-artist-bio"),
                $here)
    $found = foreach ($p in $places) {
        if (Test-Path $p) { Get-ChildItem $p -Filter "podbox-*.zip" -File -ErrorAction SilentlyContinue }
    }
    $newest = $found | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $newest) {
        Write-Host "No PodBox build (podbox-*.zip) found in Downloads, Documents\Claude\podbox-artist-bio or this folder."
        Write-Host "Give its path:  .\Install PodBox.ps1 C:\path\to\podbox-....zip"
        Finish 1
    }
    $Zip = $newest.FullName
}
if (-not (Test-Path $Zip)) { Write-Host "Can't find $Zip"; Finish 1 }

Add-Type -AssemblyName System.IO.Compression.FileSystem
$want = $null
$archive = [System.IO.Compression.ZipFile]::OpenRead($Zip)
try {
    $entry = $archive.Entries | Where-Object { $_.FullName -eq ".rockbox/rockbox-info.txt" } | Select-Object -First 1
    $hasTools = [bool]($archive.Entries | Where-Object { $_.FullName -eq ".rockbox/tools/database_pb.exe" })
    if ($entry) {
        $reader = New-Object System.IO.StreamReader($entry.Open())
        $info = $reader.ReadToEnd()
        $reader.Close()
        $m = [regex]::Match($info, "(?m)^Version:\s*(\S+)")
        if ($m.Success) { $want = $m.Groups[1].Value }
    }
} finally { $archive.Dispose() }
if (-not $want) { Write-Host "$Zip isn't a PodBox build: it has no .rockbox\rockbox-info.txt."; Finish 1 }
Write-Host "PodBox build: $(Split-Path $Zip -Leaf), version $want"
if (-not $hasTools) {
    Write-Host "This build has no desktop tools (.rockbox\tools). Use the -tools zip, or the iPod keeps older tools."
    Finish 1
}

# ---- the iPod ---------------------------------------------------------------

$drives = @(Get-PSDrive -PSProvider FileSystem | Where-Object { Test-Path (Join-Path $_.Root ".rockbox\rockbox-info.txt") } | ForEach-Object { $_.Root })
if ($drives.Count -eq 0) { Write-Host "Can't find the iPod: no drive has PodBox on it. Is it plugged in?"; Finish 1 }
$ipod = $drives[0]
if ($drives.Count -gt 1) {
    $answer = Read-Host ("PodBox is on " + ($drives -join ", ") + ". Which is the iPod to install on? Type its letter")
    $ipod = ($answer.Trim().TrimEnd(":", "\").ToUpper()) + ":\"
    if (-not (Test-Path (Join-Path $ipod ".rockbox"))) { Write-Host "No PodBox on $ipod. Nothing has been installed."; Finish 1 }
}
$letter = $ipod.TrimEnd("\")
$db = Join-Path $ipod ".rockbox\library\database"
$stamp = Join-Path $ipod "Artwork\.liner-notes-last-run"
Write-Host "iPod: $letter"

# ---- the settings -----------------------------------------------------------

function Setting($name, $block) {
    $line = $null
    if (Test-Path $conf) {
        $line = Select-String -Path $conf -Pattern ("^\s*" + [regex]::Escape($name) + "\s*=") | Select-Object -First 1
    }
    if ($line) {
        $v = ($line.Line -split '=', 2)[1].Split('#')[0].Trim().ToLower()
        return $v -in @('yes', 'true', 'on', '1')
    }
    Add-Content -Path $conf -Value ("`r`n" + $block)
    Write-Host "Added '$name = no' to the settings file"
    return $false
}

$refresh = Setting "refresh after podbox install" (
    "# yes or no: whether installing a new PodBox build also runs all of Update`r`n" +
    "# iPod (the notes wiki, photos, database and art cache). no runs only its`r`n" +
    "# database, art cache and sound analysis steps, unless the iPod has new music`r`n" +
    "# or its database had to be rebuilt.`r`n" +
    "refresh after podbox install = no")
$check = Setting "check disk" (
    "# yes or no: at the end of Update iPod, check the iPod's disk, read only, for`r`n" +
    "# damage Windows doesn't always warn about (such as files sharing space). On`r`n" +
    "# a full iPod it can take 10 minutes or more. Any question it asks is`r`n" +
    "# answered for you.`r`ncheck disk = no")

# ---- the disk check ---------------------------------------------------------

if ($check) {
    # A read-only disk check first: writing to a damaged disk can spread the damage.
    # chkdsk asks questions even read only ("Convert lost chains to files?"):
    # 'N' answers them, so it never waits at the keyboard.
    Write-Host "Checking the iPod's disk, read only. On a full iPod this can take 10 minutes or more;"
    Write-Host "chkdsk's own messages show below while it works. It changes nothing, so Ctrl+C is safe."
    Write-Host "Windows will say 'Access is denied' and that the volume is in use: that's normal. The check only reads the iPod."
    $t = [Diagnostics.Stopwatch]::StartNew()
    'N' | chkdsk $letter
    $code = $LASTEXITCODE
    Write-Host ("Disk check took {0:mm\:ss}" -f $t.Elapsed)
    if ($code -ge 3) {
        Write-Host "The disk check found errors on the iPod, or couldn't run. Nothing has been installed."
        Write-Host "Close any programs and File Explorer windows using the iPod, then in PowerShell as administrator run:  echo N | chkdsk $letter /f /x"
        Finish 1
    }
    Write-Host "Disk OK"
}

# ---- installing -------------------------------------------------------------

Expand-Archive -Path $Zip -DestinationPath $ipod -Force
$ver = (Select-String -Path (Join-Path $ipod ".rockbox\rockbox-info.txt") -Pattern "^Version").Line
Write-Host $ver
if ($ver -notmatch [regex]::Escape($want)) {
    Write-Host "WARNING: the iPod reports a different version from the zip ($want). Stopping here."
    Finish 1
}

$problems = @()
if (-not (Test-Path (Join-Path $db "database_idx.tcd"))) { $problems += "main database file missing" }
if (Get-ChildItem $db -Filter "*.new" -ErrorAction SilentlyContinue) { $problems += "half-saved .new files" }
if (Test-Path (Join-Path $db "database_swap.tcd"))       { $problems += "unfinished save marker" }
if (Test-Path (Join-Path $db "database_rebuild.tcd"))    { $problems += "unfinished rebuild marker" }

if ($problems.Count -gt 0) {
    Write-Host ("Database needs rebuilding: " + ($problems -join ", "))
    $broken = Join-Path $ipod ".rockbox\library\database_broken"
    if (Test-Path $broken) { Remove-Item $broken -Recurse -Force }
    Rename-Item $db "database_broken"
    New-Item $db -ItemType Directory | Out-Null
    & (Join-Path $ipod ".rockbox\tools\database_pb.exe") --rebuild $ipod
} else { Write-Host "Database OK" }

# New music since the last refresh? Album folders change their artist folder's date.
$last = if (Test-Path $stamp) { (Get-Item $stamp -Force).LastWriteTime } else { [datetime]::MinValue }
$music = Join-Path $ipod "Music"
$newMusic = $false
if (Test-Path $music) {
    $newest = @(Get-Item $music) + @(Get-ChildItem $music -Directory -Force) |
              Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $newMusic = $newest.LastWriteTime -gt $last
    if ($newMusic) { Write-Host ("New music since last refresh: " + $newest.Name) } else { Write-Host "No new music" }
}

# ---- the work on this PC ----------------------------------------------------

# The disk was checked above, so Update iPod doesn't check it again
if ($check) { $env:PODBOX_DISK_CHECKED = "1" }
$bat = Join-Path $here "Update iPod.bat"
Push-Location $here
try {
    if ($refresh -or $problems.Count -gt 0 -or $newMusic) {
        if ($refresh) { Write-Host "refresh after podbox install = yes" }
        cmd /c "`"$bat`""
        New-Item $stamp -ItemType File -Force | Out-Null
    } else {
        Write-Host "Updating the database, art cache and sound analysis on this PC, with the new build's tools"
        cmd /c "`"$bat`" library"
    }
} finally {
    Pop-Location
    Remove-Item Env:PODBOX_DISK_CHECKED -ErrorAction SilentlyContinue
}
Write-Host "Done - eject the iPod in File Explorer before unplugging it. It restarts itself to load the new build."
