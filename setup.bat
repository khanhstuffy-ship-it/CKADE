@echo off
REM CKADE - cai 1 lenh tren may moi (Windows). Chay: setup.bat
cd /d "%~dp0"
echo [1/4] Tao moi truong ao .venv ...
python -m venv .venv || goto :err
call .venv\Scripts\activate.bat
echo [2/4] Nang cap pip ...
python -m pip install --upgrade pip -q
echo [3/4] Cai thu vien ...
REM Dung `python -m pip` thay vi pip.exe: mot so may bi Device Guard/WDAC chan .exe khong ky.
python -m pip install -r requirements.txt -q || goto :err
echo [4/4] Tai Chromium cho Playwright ...
python -m playwright install chromium || goto :err
echo.
echo XONG. Sua data\mst_input.csv roi chay:  run.bat
goto :eof
:err
echo LOI khi cai dat. Kiem tra da cai Python 3 chua (python --version).
exit /b 1
