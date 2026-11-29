@echo off
for /d %%Y in ("%APPDATA%\Autodesk\Revit\Addins\*") do (
  if exist "%%Y\DatumToolkit.addin" del /q "%%Y\DatumToolkit.addin"
  if exist "%%Y\DatumToolkit" rmdir /s /q "%%Y\DatumToolkit"
)
echo Datum Toolkit plugin removed (scripts in %LOCALAPPDATA%\UniversalToolkit kept).
pause
