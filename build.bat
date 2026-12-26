@echo off
python -c "import os; from core.icon import build_ico_bytes; os.makedirs('assets', exist_ok=True); open('assets/darkawake.ico','wb').write(build_ico_bytes('active', 64))"
pyinstaller --noconfirm --onefile --windowed --name DarkAwake --icon assets/darkawake.ico --exclude-module tkinter --exclude-module matplotlib --exclude-module numpy --exclude-module PIL --clean dark_awake.py
echo Done! Output: dist\DarkAwake.exe
