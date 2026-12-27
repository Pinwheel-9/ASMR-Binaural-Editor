@echo off
chcp 65001 >nul
rem 학습 bat 들이 같이 쓰는 준비. 음원을 읽는 작업은 뒤에 ffmpeg 를 붙여 부름
call "%~dp0setup_tools.bat" python || exit /b 1
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
"%PY%" -c "import numpy, sherpa_onnx" 2>nul || "%PY%" -m pip install numpy==2.1.3 sherpa_onnx==2.0.4
"%PY%" -c "import sklearn, scipy" 2>nul || "%PY%" -m pip install scikit-learn==1.6.1
"%PY%" -c "import sklearn, scipy" 2>nul || "%PY%" -m pip install scikit-learn scipy
"%PY%" -c "import numpy, sherpa_onnx, sklearn" || (echo Could not install the required Python packages. Check your internet connection. & exit /b 1)
if /i not "%~1"=="ffmpeg" exit /b 0
if exist "%~dp0ffmpeg_path.txt" for /f "usebackq delims=" %%F in ("%~dp0ffmpeg_path.txt") do if exist "%%F\ffmpeg.exe" set "PATH=%%F;%PATH%"
if exist "%~dp0ffmpeg\bin\ffmpeg.exe" set "PATH=%~dp0ffmpeg\bin;%PATH%"
where ffmpeg >nul 2>nul && exit /b 0
if exist "C:\ffmpeg\bin\ffmpeg.exe" set "PATH=C:\ffmpeg\bin;%PATH%"
if exist "C:\Program Files\ffmpeg\bin\ffmpeg.exe" set "PATH=C:\Program Files\ffmpeg\bin;%PATH%"
where ffmpeg >nul 2>nul && exit /b 0
call "%~dp0setup_tools.bat" ffmpeg
