@echo off
REM ============================================================
REM  llm-fit - build do executavel Windows (llm-fit.exe)
REM  Requer Python 3.10+ instalado. O PyInstaller e um extra de
REM  build, NAO uma dependencia do llm-fit.
REM ============================================================
setlocal

python -m pip install --upgrade pyinstaller
if errorlevel 1 goto :erro

python -m PyInstaller --onefile --console --name llm-fit app.py
if errorlevel 1 goto :erro

echo.
echo ============================================================
echo  Pronto! Executavel gerado em: dist\llm-fit.exe
echo  Teste com:  dist\llm-fit.exe
echo               dist\llm-fit.exe --json
echo ============================================================
goto :fim

:erro
echo.
echo [ERRO] O build falhou. Veja as mensagens acima.
exit /b 1

:fim
endlocal
