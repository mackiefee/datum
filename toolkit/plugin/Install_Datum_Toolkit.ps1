param(
    [switch]$Silent
)

$ErrorActionPreference = "Stop"

$pluginRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$distNet48 = Join-Path $pluginRoot "dist\net48"
$distNet8  = Join-Path $pluginRoot "dist\net8"
$distScripts = Join-Path $pluginRoot "dist\scripts"

if (-not (Test-Path (Join-Path $distNet48 "DatumToolkit.dll")) -or -not (Test-Path (Join-Path $distNet8 "DatumToolkit.dll"))) {
    Write-Host "Building plugin binaries first..." -ForegroundColor Cyan
    & (Join-Path $pluginRoot "Build_Plugin.ps1")
}

# 1. Sync scripts to %LocalAppData%\UniversalToolkit
$localToolkitDir = Join-Path $env:LOCALAPPDATA "UniversalToolkit"
$localModulesDir = Join-Path $localToolkitDir "modules"
$localDataDir    = Join-Path $localToolkitDir "data"

New-Item -ItemType Directory -Force -Path $localToolkitDir | Out-Null
New-Item -ItemType Directory -Force -Path $localModulesDir | Out-Null
New-Item -ItemType Directory -Force -Path $localDataDir    | Out-Null

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  Datum Universal Toolkit - All-Version Revit Installer   " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

$utSrc = Join-Path $distScripts "Universal_Toolkit.py"
if (Test-Path $utSrc) {
    Copy-Item $utSrc (Join-Path $localToolkitDir "Universal_Toolkit.py") -Force
    Write-Host "[OK] Synced Universal_Toolkit.py -> $localToolkitDir" -ForegroundColor Green
}

foreach ($mod in @("Room_Sets.py", "Ceiling_Slope_Align.py")) {
    $mSrc = Join-Path $distScripts $mod
    if (Test-Path $mSrc) {
        Copy-Item $mSrc (Join-Path $localModulesDir $mod) -Force
        Write-Host "[OK] Synced $mod -> $localModulesDir" -ForegroundColor Green
    }
}

$libSrc = Join-Path $pluginRoot "dist\Lib"
if (Test-Path $libSrc) {
    $libDst = Join-Path $localToolkitDir "Lib"
    if (-not (Test-Path (Join-Path $libDst "os.py"))) {
        Copy-Item $libSrc $libDst -Recurse -Force
    }
    Write-Host "[OK] IronPython stdlib -> $libDst" -ForegroundColor Green
}

# 2. Discover all Revit versions (2018 - 2027)
$addinsBase = Join-Path $env:APPDATA "Autodesk\Revit\Addins"
New-Item -ItemType Directory -Force -Path $addinsBase | Out-Null

$years = New-Object System.Collections.Generic.HashSet[int]

# Check existing %APPDATA%\Autodesk\Revit\Addins\<Year>
Get-ChildItem $addinsBase -Directory -ErrorAction SilentlyContinue | ForEach-Object {
    $yr = 0
    if ([int]::TryParse($_.Name, [ref]$yr) -and $yr -ge 2018 -and $yr -le 2030) {
        [void]$years.Add($yr)
    }
}

# Check installed C:\Program Files\Autodesk\Revit <Year>
Get-ChildItem "C:\Program Files\Autodesk" -Directory -Filter "Revit *" -ErrorAction SilentlyContinue | ForEach-Object {
    if ($_.Name -match "^Revit\s+(\d{4})$") {
        $yr = [int]$Matches[1]
        if ($yr -ge 2018 -and $yr -le 2030) {
            [void]$years.Add($yr)
        }
    }
}

if ($years.Count -eq 0) {
    foreach ($yr in 2018..2026) {
        [void]$years.Add($yr)
    }
}

$sortedYears = $years | Sort-Object
$installedCount = 0

foreach ($yr in $sortedYears) {
    $yearAddinsDir = Join-Path $addinsBase "$yr"
    $buildId = "b" + (Get-Date -Format "yyyyMMddHHmmss")
    $pluginBase = Join-Path $yearAddinsDir "DatumToolkit"
    $targetPluginDir = Join-Path $pluginBase $buildId
    $targetScriptsDir = Join-Path $targetPluginDir "scripts"
    $addinFile = Join-Path $yearAddinsDir "DatumToolkit.addin"

    New-Item -ItemType Directory -Force -Path $targetPluginDir | Out-Null
    New-Item -ItemType Directory -Force -Path $targetScriptsDir | Out-Null

    $isNet8 = ($yr -ge 2025)
    $srcRuntimeDir = if ($isNet8) { $distNet8 } else { $distNet48 }
    $runtimeLabel = if ($isNet8) { ".NET 8.0 (IronPython 3.4.2)" } else { ".NET Framework 4.8 (IronPython 3.4.1)" }

    # Copy runtime & plugin DLLs (use try/catch in case Revit is currently running and locking a DLL)
    $lockedFiles = @()
    Get-ChildItem $srcRuntimeDir -File | ForEach-Object {
        $destFile = Join-Path $targetPluginDir $_.Name
        try {
            Copy-Item $_.FullName $destFile -Force
        } catch {
            $lockedFiles += $_.Name
        }
    }

    # Copy bundled scripts fallback
    Get-ChildItem $distScripts -File | ForEach-Object {
        $destScript = Join-Path $targetScriptsDir $_.Name
        Copy-Item $_.FullName $destScript -Force
    }

    # Unblock files in case downloaded from web/zip
    Get-ChildItem $targetPluginDir -Recurse -File -ErrorAction SilentlyContinue | ForEach-Object {
        try { Unblock-File -Path $_.FullName -ErrorAction SilentlyContinue } catch {}
    }

    # Generate DatumToolkit.addin manifest
    $addinXml = @"
<?xml version="1.0" encoding="utf-8" standalone="no"?>
<RevitAddIns>
  <AddIn Type="Application">
    <Name>Datum Universal Toolkit</Name>
    <Assembly>DatumToolkit\$buildId\DatumToolkit.dll</Assembly>
    <AddInId>8D8A6B91-4E2F-4C1A-9F34-7B2D5E1A9C01</AddInId>
    <FullClassName>DatumToolkit.App</FullClassName>
    <VendorId>DATUM</VendorId>
    <VendorDescription>Datum BIM &amp; VDC Platform</VendorDescription>
  </AddIn>
</RevitAddIns>
"@
    [System.IO.File]::WriteAllText($addinFile, $addinXml, (New-Object System.Text.UTF8Encoding($false)))

    # remove previous builds (and legacy flat files) that are not locked by a running Revit
    Get-ChildItem $pluginBase -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -ne $buildId } | ForEach-Object {
        try { Remove-Item $_.FullName -Recurse -Force -ErrorAction Stop } catch {}
    }
    Get-ChildItem $pluginBase -File -ErrorAction SilentlyContinue | ForEach-Object {
        try { Remove-Item $_.FullName -Force -ErrorAction Stop } catch {}
    }

    if ($lockedFiles.Count -gt 0) {
        Write-Host "[OK] Revit $yr [$runtimeLabel] -> Updated manifest & scripts (DLL in use by running Revit)" -ForegroundColor Yellow
    } else {
        Write-Host "[OK] Revit $yr [$runtimeLabel] -> Installed to $yearAddinsDir" -ForegroundColor Green
    }
    $installedCount++
}

Write-Host "----------------------------------------------------------" -ForegroundColor Cyan
Write-Host "Successfully installed Datum Universal Toolkit for $installedCount Revit versions!" -ForegroundColor Green
Write-Host "When you start any Revit version (2018-2026), Universal Toolkit will launch automatically," -ForegroundColor Gray
Write-Host "and the 'Datum' Ribbon tab will be available with Universal Toolkit, Room Sets, and Ceiling Align." -ForegroundColor Gray


