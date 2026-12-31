@echo off
chcp 65001 >nul
cd /d "%~dp0"

rem 파이썬: 프로그램 폴더의 python, 없으면 PC에 설치된 것, 둘 다 없으면 받음
call "%~dp0setup_tools.bat" python || (pause & exit /b 1)

set "FFMPEG_BIN="
if exist "%~dp0ffmpeg\bin\ffmpeg.exe" set "PATH=%~dp0ffmpeg\bin;%PATH%"
if exist "%~dp0ffmpeg_path.txt" for /f "usebackq delims=" %%F in ("%~dp0ffmpeg_path.txt") do if exist "%%F\ffmpeg.exe" set "PATH=%%F;%PATH%"
where ffmpeg >nul 2>nul && goto :ffmpeg_ok

for %%D in (
    "C:\ffmpeg\bin"
    "C:\Program Files\ffmpeg\bin"
) do (
    if exist "%%~D\ffmpeg.exe" (
        set "FFMPEG_BIN=%%~D"
        goto :found_ffmpeg
    )
)

rem 어디에도 없으면 프로그램 폴더의 ffmpeg 에 받음. 받지 못하면 직접 고름
call "%~dp0setup_tools.bat" ffmpeg && goto :ffmpeg_ok

:pick_ffmpeg
echo Select ffmpeg.exe in the file dialog...
for /f "usebackq delims=" %%F in (`powershell -NoProfile -Sta -Command "Add-Type -AssemblyName System.Windows.Forms; $d = New-Object System.Windows.Forms.OpenFileDialog; $d.Title = 'Select ffmpeg.exe'; $d.Filter = 'ffmpeg.exe|ffmpeg.exe|Executables|*.exe'; if ($d.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { $d.FileName }"`) do (
    set "FFMPEG_EXE=%%F"
)

if not defined FFMPEG_EXE (
    echo Selection cancelled.
    pause
    exit /b 1
)

for %%F in ("%FFMPEG_EXE%") do set "FFMPEG_BIN=%%~dpF"
if "%FFMPEG_BIN:~-1%"=="\" set "FFMPEG_BIN=%FFMPEG_BIN:~0,-1%"

if not exist "%FFMPEG_BIN%\ffmpeg.exe" (
    echo ffmpeg.exe is not there. Please choose again.
    set "FFMPEG_EXE="
    goto :pick_ffmpeg
)

:found_ffmpeg
set "PATH=%FFMPEG_BIN%;%PATH%"
echo Using ffmpeg from: %FFMPEG_BIN%

>"%~dp0ffmpeg_path.txt" echo(%FFMPEG_BIN%
echo The ffmpeg location is saved in the program folder only. Windows settings are not changed.

:ffmpeg_ok
where ffmpeg >nul 2>nul || (echo ffmpeg check failed & pause & exit /b 1)

"%PY%" -c "import numpy, sherpa_onnx" 2>nul || "%PY%" -m pip install numpy==2.1.3 sherpa_onnx==2.0.4
"%PY%" -c "import numpy, sherpa_onnx" || (echo Could not install the required Python packages. Check your internet connection. & pause & exit /b 1)
set M=sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17
rem redo if the last unpack was interrupted (archive still there)
if exist "models\m.tar.bz2" if exist "models\%M%" rmdir /s /q "models\%M%"
if not exist "models\%M%\model.int8.onnx" (
    echo Downloading the speech recognition model, first run only...
    if not exist models mkdir models
    call "%~dp0setup_tools.bat" download "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/%M%.tar.bz2" "%~dp0models\m.tar.bz2" 7d1efa2138a65b0b488df37f8b89e3d91a60676e416f515b952358d83dfd347e || (pause & exit /b 1)
    "%PY%" -c "import tarfile; tarfile.open('models/m.tar.bz2','r:bz2').extractall('models')" || (pause & exit /b 1)
    del models\m.tar.bz2
)
set T=sherpa-onnx-ced-mini-audio-tagging-2024-04-19
rem redo if the last unpack was interrupted (archive still there)
if exist "models\t.tar.bz2" if exist "models\%T%" rmdir /s /q "models\%T%"
if not exist "models\%T%\model.int8.onnx" (
    echo Downloading the audio classification model, first run only...
    call "%~dp0setup_tools.bat" download "https://github.com/k2-fsa/sherpa-onnx/releases/download/audio-tagging-models/%T%.tar.bz2" "%~dp0models\t.tar.bz2" bec8bfa0af2c20ec3a9e7c6dd6c92d0fb6e96d6b25370ebe7a48e7283a60a02c || (pause & exit /b 1)
    "%PY%" -c "import tarfile; tarfile.open('models/t.tar.bz2','r:bz2').extractall('models')" || (pause & exit /b 1)
    del models\t.tar.bz2
)
"%PY%" -c "import tkinterdnd2" 2>nul || "%PY%" -m pip install tkinterdnd2==0.4.3
start "" "%PYW%" gui.py