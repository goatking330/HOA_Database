@echo off
setlocal

for %%I in ("%~dp0..") do set "ROOT=%%~fI"
cd /d "%ROOT%"

echo Stopping any app that is currently using port 5000...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$connections = Get-NetTCPConnection -LocalPort 5000 -State Listen -ErrorAction SilentlyContinue; " ^
  "if ($connections) { $connections | ForEach-Object { try { Stop-Process -Id $_.OwningProcess -Force -ErrorAction Stop; Write-Host ('Stopped process ' + $_.OwningProcess); } catch { Write-Host ('Could not stop process ' + $_.OwningProcess + ': ' + $_.Exception.Message); } } } else { Write-Host 'No listener found on port 5000.' }"

echo.
echo Starting Flask app from %ROOT% ...

where python >nul 2>nul
if %errorlevel%==0 (
    start "HOA Flask App" cmd /k "cd /d \"%ROOT%\" && python app.py"
    goto :done
)

where py >nul 2>nul
if %errorlevel%==0 (
    start "HOA Flask App" cmd /k "cd /d \"%ROOT%\" && py -3 app.py"
    goto :done
)

echo Python was not found in PATH.
exit /b 1

:done
echo.
echo The app is restarting in a new window.
echo Wait a few seconds, then refresh the dashboard with Ctrl+F5.
exit /b 0
