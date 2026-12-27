@echo off
rem Gera dist\OptiLock.exe  /  Builds dist\OptiLock.exe
rem Precisa do Python (python.org, marque "Add to PATH"). Execute na pasta do projeto.
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed --name OptiLock --icon assets\icon.ico --collect-all customtkinter --hidden-import pystray._win32 optilock.pyw
if errorlevel 1 (
    echo.
    echo DEU ERRO na geracao / BUILD FAILED. Veja as mensagens acima / See the messages above.
) else (
    echo.
    echo Pronto / Done! dist\OptiLock.exe
)
pause
