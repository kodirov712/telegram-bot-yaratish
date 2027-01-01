@echo off
chcp 65001 >nul
title Bot
cd /d "%~dp0"
if not exist "BOSHLASH.py" (
  echo Avval zip faylni oching: sichqonchaning ong tugmasi, "Extract All" / "Izvlech vse".
  pause
  exit /b 1
)
set PYTHONUTF8=1
set UV_CACHE_DIR=%~dp0tools\cache
set UV_PYTHON_INSTALL_DIR=%~dp0tools\python
if not exist tools mkdir tools
if not exist tools\uv.exe (
  echo Yuklanmoqda, kuting...
  curl.exe -fL -o tools\uv.zip https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip && tar.exe -xf tools\uv.zip -C tools
)
if not exist tools\uv.exe (
  echo XATO: yuklab bolmadi. Internetni tekshirib, qayta urining.
  pause
  exit /b 1
)
tools\uv.exe run --no-project --managed-python --python 3.13 --with-requirements requirements.txt BOSHLASH.py
echo.
pause
