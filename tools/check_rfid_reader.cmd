@echo off
setlocal

for %%I in ("%~dp0..") do set "ROOT=%%~fI"
cd /d "%ROOT%"

where python >nul 2>nul
if %errorlevel%==0 (
    python "%ROOT%\rfid_reader.py" %*
    exit /b %errorlevel%
)

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%ROOT%\rfid_reader.py" %*
    exit /b %errorlevel%
)

echo Python was not found in PATH.
echo Install Python or use the full path to python.exe.
exit /b 1
