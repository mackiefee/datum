$ErrorActionPreference = "Stop"

$pluginRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$toolkitRoot = Split-Path -Parent $pluginRoot
$csFile = Join-Path $pluginRoot "DatumToolkit.cs"
$csWidget = Join-Path $pluginRoot "HealthRibbonWidget.cs"
$csFile2 = Join-Path $pluginRoot "HealthPane.cs"

$distNet48 = Join-Path $pluginRoot "dist\net48"
$distNet8  = Join-Path $pluginRoot "dist\net8"
$distScripts = Join-Path $pluginRoot "dist\scripts"

New-Item -ItemType Directory -Force -Path $distNet48 | Out-Null
New-Item -ItemType Directory -Force -Path $distNet8  | Out-Null
New-Item -ItemType Directory -Force -Path $distScripts | Out-Null

$csc = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$wpf48 = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\WPF"

# 1. Compile .NET Framework 4.8 build (Revit 2018 - 2024)
$revit48Dir = $null
foreach ($yr in @("2020", "2021", "2022", "2023", "2024", "2019", "2018")) {
    $cand = "C:\Program Files\Autodesk\Revit $yr"
    if (Test-Path (Join-Path $cand "RevitAPI.dll")) {
        $revit48Dir = $cand
        break
    }
}
if (-not $revit48Dir) {
    throw "Could not find any Revit 2018-2024 installation for net48 compilation."
}

$out48 = Join-Path $distNet48 "DatumToolkit.dll"
Write-Host "[1/4] Compiling net48 DatumToolkit.dll against $revit48Dir ..." -ForegroundColor Cyan
& $csc /nologo /target:library /optimize+ /out:$out48 `
    "/r:$revit48Dir\RevitAPI.dll" `
    "/r:$revit48Dir\RevitAPIUI.dll" `
    "/r:$revit48Dir\AdWindows.dll" `
    "/r:$wpf48\PresentationCore.dll" `
    "/r:$wpf48\PresentationFramework.dll" `
    "/r:$wpf48\WindowsBase.dll" `
    "/r:C:\Windows\Microsoft.NET\Framework64\v4.0.30319\System.Xaml.dll" `
    $csFile $csWidget
if ($LASTEXITCODE -ne 0) {
    throw "net48 compilation failed with exit code $LASTEXITCODE"
}
Write-Host "      -> Built $out48" -ForegroundColor Green

# 2. Compile .NET 8.0 build (Revit 2025 - 2026+)
$revit8Dir = $null
foreach ($yr in @("2025", "2026", "2027")) {
    $cand = "C:\Program Files\Autodesk\Revit $yr"
    if (Test-Path (Join-Path $cand "RevitAPI.dll")) {
        $revit8Dir = $cand
        break
    }
}
if (-not $revit8Dir) {
    throw "Could not find any Revit 2025-2026 installation for net8 compilation."
}

$netCoreBase = "C:\Program Files\dotnet\shared\Microsoft.NETCore.App"
$wpfCoreBase = "C:\Program Files\dotnet\shared\Microsoft.WindowsDesktop.App"
$ver8 = Get-ChildItem $netCoreBase -Directory | Where-Object { $_.Name -like "8.*" } | Sort-Object Name -Descending | Select-Object -First 1
if (-not $ver8) {
    throw "Could not find Microsoft.NETCore.App 8.x runtime."
}
$net8Dir = $ver8.FullName
$wpf8Dir = Join-Path $wpfCoreBase $ver8.Name

$out8 = Join-Path $distNet8 "DatumToolkit.dll"
Write-Host "[2/4] Compiling net8 DatumToolkit.dll against $revit8Dir and .NET $($ver8.Name) ..." -ForegroundColor Cyan
& $csc /nologo /noconfig /nostdlib /target:library /optimize+ /nowarn:1701,1702 /out:$out8 `
    "/r:$net8Dir\System.Private.CoreLib.dll" `
    "/r:$net8Dir\System.Runtime.dll" `
    "/r:$net8Dir\System.Collections.dll" `
    "/r:$net8Dir\System.IO.FileSystem.dll" `
    "/r:$net8Dir\System.Text.RegularExpressions.dll" `
    "/r:$net8Dir\System.Reflection.dll" `
    "/r:$net8Dir\System.Runtime.Extensions.dll" `
    "/r:$net8Dir\System.Threading.dll" `
    "/r:$net8Dir\System.ObjectModel.dll" `
    "/r:$net8Dir\System.ComponentModel.dll" `
    "/r:$net8Dir\System.ComponentModel.Primitives.dll" `
    "/r:$net8Dir\System.Collections.NonGeneric.dll" `
    "/r:$net8Dir\System.Linq.dll" `
    "/r:$net8Dir\System.Globalization.dll" `
    "/r:$net8Dir\System.Memory.dll" `
    "/r:$net8Dir\System.Runtime.InteropServices.dll" `
    "/r:$net8Dir\System.Diagnostics.Debug.dll" `
    "/r:$net8Dir\System.Text.Encoding.Extensions.dll" `
    "/r:$net8Dir\System.Drawing.Primitives.dll" `
    "/r:$net8Dir\System.Private.Uri.dll" `
    "/r:$net8Dir\System.ComponentModel.TypeConverter.dll" `
    "/r:$net8Dir\mscorlib.dll" `
    "/r:$wpf8Dir\PresentationCore.dll" `
    "/r:$wpf8Dir\PresentationFramework.dll" `
    "/r:$wpf8Dir\WindowsBase.dll" `
    "/r:$wpf8Dir\System.Xaml.dll" `
    "/r:$revit8Dir\RevitAPI.dll" `
    "/r:$revit8Dir\RevitAPIUI.dll" `
    "/r:$revit8Dir\AdWindows.dll" `
    $csFile $csWidget
if ($LASTEXITCODE -ne 0) {
    throw "net8 compilation failed with exit code $LASTEXITCODE"
}
Write-Host "      -> Built $out8" -ForegroundColor Green

# 3. Bundle IronPython 3.4 runtime DLLs for net48 and net8
$rps48 = "$env:APPDATA\Autodesk\Revit\Addins\2020\RevitPythonShell"
$ipy48Files = @(
    "IronPython.dll",
    "IronPython.Modules.dll",
    "IronPython.SQLite.dll",
    "IronPython.Wpf.dll",
    "Microsoft.Dynamic.dll",
    "Microsoft.Scripting.dll",
    "Microsoft.Scripting.Metadata.dll",
    "System.Buffers.dll",
    "System.Memory.dll",
    "System.Numerics.Vectors.dll",
    "System.Runtime.CompilerServices.Unsafe.dll"
)
Write-Host "[3/4] Bundling IronPython runtimes into dist\net48 and dist\net8 ..." -ForegroundColor Cyan
foreach ($f in $ipy48Files) {
    $src = Join-Path $rps48 $f
    if (Test-Path $src) {
        Copy-Item $src (Join-Path $distNet48 $f) -Force
    }
}

$rps8 = "$env:APPDATA\Autodesk\Revit\Addins\2026\RevitPythonShell"
$ipy8Files = @(
    "IronPython.dll",
    "IronPython.Modules.dll",
    "IronPython.SQLite.dll",
    "IronPython.Wpf.dll",
    "Microsoft.Dynamic.dll",
    "Microsoft.Scripting.dll",
    "Microsoft.Scripting.Metadata.dll",
    "Mono.Unix.dll"
)
foreach ($f in $ipy8Files) {
    $src = Join-Path $rps8 $f
    if (Test-Path $src) {
        Copy-Item $src (Join-Path $distNet8 $f) -Force
    }
}

# 4. Copy latest Python scripts into dist\scripts
Write-Host "[4/4] Packaging Python scripts into dist\scripts ..." -ForegroundColor Cyan
foreach ($py in @("Universal_Toolkit.py", "Room_Sets.py", "Ceiling_Slope_Align.py")) {
    $src = Join-Path $toolkitRoot $py
    if (Test-Path $src) {
        Copy-Item $src (Join-Path $distScripts $py) -Force
        Write-Host "      -> Packaged $py" -ForegroundColor Green
    }
}

Write-Host "Build completed successfully!" -ForegroundColor Green




