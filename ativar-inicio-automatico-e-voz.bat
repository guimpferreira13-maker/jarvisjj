@echo off
setlocal
title JARVIS - Configurar Arranque Automatico e Hey Jarvis
cd /d "%~dp0"

echo ========================================================
echo   JARVIS - Ativacao de Arranque Automatico e Hey Jarvis
echo ========================================================
echo.

set "PY=C:\Users\Guilherme\AppData\Local\Programs\Python\Python311\python.exe"
set "PYW=C:\Users\Guilherme\AppData\Local\Programs\Python\Python311\pythonw.exe"
if not exist "%PY%" (
    for /f "delims=" %%i in ('where python 2^>nul') do set "PY=%%i"
)
if not exist "%PYW%" (
    for /f "delims=" %%i in ('where pythonw 2^>nul') do set "PYW=%%i"
)

echo [1/3] A ativar Wake Word nas configuracoes do JARVIS...
"%PY%" -c "from memory.config_manager import save_wake_word_enabled; save_wake_word_enabled(True); print('Wake Word ativado com sucesso!')"

echo.
echo [2/3] A configurar arranque automatico no Windows...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$w = New-Object -ComObject WScript.Shell;" ^
  "$p = [Environment]::GetFolderPath('Startup') + '\JARVIS_WakeListener.lnk';" ^
  "$s = $w.CreateShortcut($p);" ^
  "$s.TargetPath = '%PYW%';" ^
  "$s.Arguments = '\"%CD%\wake_listener.py\"';" ^
  "$s.WorkingDirectory = '%CD%';" ^
  "$s.IconLocation = '%CD%\config\jarvis.ico,0';" ^
  "$s.Description = 'JARVIS - Hey Jarvis Background Listener';" ^
  "$s.WindowStyle = 7;" ^
  "$s.Save();" ^
  "Write-Host 'Atalho de arranque configurado em:' $p"

echo.
echo [3/3] A iniciar o detetor de voz em segundo plano agora...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "Start-Process -FilePath '%PYW%' -ArgumentList '\"%CD%\wake_listener.py\"' -WorkingDirectory '%CD%'"

echo.
echo ========================================================
echo   TUDO PRONTO!
echo.
echo   1. Ao ligar o PC, o JARVIS fica silencioso em segundo
echo      plano no tabuleiro do sistema (junto ao relogio).
echo   2. Quando quiser acordar o JARVIS, basta dizer:
echo      "Hey Jarvis"
echo      e ele abre-se e responde automaticamente!
echo   3. Quando fechar o JARVIS, o detetor continua ativo
echo      em segundo plano a espera do proximo "Hey Jarvis".
echo ========================================================
echo.
pause
