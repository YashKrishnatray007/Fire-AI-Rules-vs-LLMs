@echo off
cd /d "%~dp0"
python -B run.py --snapshot && python -B live_report.py
if errorlevel 1 (echo Verification failed. Check the message above.) else (echo Local verification complete. See RESULTS_A.md and RESULTS_B.md.)
pause
