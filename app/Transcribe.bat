@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem 음성·영상 파일을 이 파일 위로 끌어다 놓으면 원본 옆에 _transcript.txt / .srt 를 만듭니다.
call "%~dp0setup_tools.bat" python || (pause & exit /b 1)

if exist "%~dp0ffmpeg_path.txt" for /f "usebackq delims=" %%F in ("%~dp0ffmpeg_path.txt") do if exist "%%F\ffmpeg.exe" set "PATH=%%F;%PATH%"
if exist "%~dp0ffmpeg\bin\ffmpeg.exe" set "PATH=%~dp0ffmpeg\bin;%PATH%"
where ffmpeg >nul 2>nul && goto :run
if exist "C:\ffmpeg\bin\ffmpeg.exe" set "PATH=C:\ffmpeg\bin;%PATH%"
if exist "C:\Program Files\ffmpeg\bin\ffmpeg.exe" set "PATH=C:\Program Files\ffmpeg\bin;%PATH%"
where ffmpeg >nul 2>nul && goto :run
call "%~dp0setup_tools.bat" ffmpeg || (pause & exit /b 1)

:run
"%PY%" -c "import numpy, sherpa_onnx" 2>nul || (echo Run ASMR Binaural Editor.bat once first. & pause & exit /b 1)
"%PY%" -u transcribe.py %*
echo.
pause
