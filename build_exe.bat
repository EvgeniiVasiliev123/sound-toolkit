@echo off
REM Сборка автономного SoundToolkit.exe (Windows). Результат: dist\SoundToolkit.exe
REM Нужен Python 3.10-3.12: https://www.python.org/downloads/
python -m pip install -r requirements.txt pyinstaller || exit /b 1
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name SoundToolkit ^
  --icon assets\icon.ico ^
  --add-data "assets;assets" ^
  --collect-all sounddevice ^
  --collect-all _sounddevice_data ^
  --exclude-module tkinter ^
  --exclude-module pytest ^
  run.py || exit /b 1
echo.
echo Готово: dist\SoundToolkit.exe
