@echo off
REM CKADE - chay thu thap (Windows). Doc data\mst_input.csv -> data\output\covcci_data.xlsx
cd /d "%~dp0"
call .venv\Scripts\activate.bat
set PYTHONPATH=%cd%
python -m src.main %*
