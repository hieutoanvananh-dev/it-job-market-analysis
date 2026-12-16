@echo off
setlocal
cd /d "%~dp0"
set "report=%USERPROFILE%\Microsoft\Power BI Desktop Store App\TempSaves\it-job-report.pbix72bda16f-5e5d-4058-856c-eb5b2095bcae.pbix"
if not "%~1"=="" set "report=%~f1"
if not exist "%report%" (
    echo Khong tim thay bao cao. Hay keo file .pbix vao Mo-PowerBI.cmd.
    pause
    exit /b 1
)
python -m data_ana.local_postgres start
if errorlevel 1 (
    pause
    exit /b 1
)
start "" "%report%"
