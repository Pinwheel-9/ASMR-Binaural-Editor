@echo off
rem call setup_tools.bat python  : sets PY / PYW (downloads into .\python if the PC has none)
rem call setup_tools.bat ffmpeg  : adds .\ffmpeg\bin to PATH (downloads ffmpeg.exe)
chcp 65001 >nul
set "PY_URL=https://github.com/astral-sh/python-build-standalone/releases/download/20241016/cpython-3.12.7+20241016-x86_64-pc-windows-msvc-install_only.tar.gz"
set "PY_SHA=f05531bff16fa77b53be0776587b97b466070e768e6d5920894de988bdcd547a"
set "FF_URL=https://github.com/GyanD/codexffmpeg/releases/download/7.1.1/ffmpeg-7.1.1-essentials_build.zip"
set "FF_SHA=04861d3339c5ebe38b56c19a15cf2c0cc97f5de4fa8910e4d47e5e6404e4a2d4"
set "TAR=%SystemRoot%\System32\tar.exe"
if /i "%~1"=="ffmpeg" goto :ffmpeg
if /i "%~1"=="download" (shift & goto :download)

rem ---------------- python ----------------
rem 예전 배치에서 업데이트한 경우 바깥의 python 폴더를 먼저 옮김
if not exist "%~dp0python\python.exe" if exist "%~dp0..\python\python.exe" move "%~dp0..\python" "%~dp0python" >nul
if not exist "%~dp0python\python.exe" goto :system_python
"%~dp0python\python.exe" -c "import tkinter, pip" >nul 2>nul && goto :use_local
goto :get_python

:system_python
python -c "import sys,struct,tkinter; sys.exit(0 if sys.version_info>=(3,9) and struct.calcsize('P')==8 else 1)" >nul 2>nul || goto :get_python
python -c "import numpy, sherpa_onnx" >nul 2>nul && goto :use_system
rem 필요한 패키지가 없는 파이썬에는 설치하지 않고, 전용 파이썬을 받습니다.
goto :get_python

:use_system
set "PY=python"
set "PYW=pythonw"
goto :layout

:get_python
echo Downloading Python, about 36 MB, first run only. It stays in the program folder and is not installed on the PC.
call :download "%PY_URL%" "%~dp0python.tar.gz" %PY_SHA% || exit /b 1
if exist "%~dp0_unpack" rmdir /s /q "%~dp0_unpack"
mkdir "%~dp0_unpack"
"%TAR%" -xf "%~dp0python.tar.gz" -C "%~dp0_unpack" || goto :unpack_failed
if exist "%~dp0python" rmdir /s /q "%~dp0python"
move "%~dp0_unpack\python" "%~dp0python" >nul || goto :unpack_failed
rmdir /s /q "%~dp0_unpack"
del "%~dp0python.tar.gz"

:use_local
set "PY=%~dp0python\python.exe"
set "PYW=%~dp0python\pythonw.exe"
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"

:layout
if not exist "%~dp0..\gui.py" exit /b 0
"%PY%" "%~dp0migrate_layout.py" || exit /b 1
exit /b 0

rem ---------------- ffmpeg ----------------
:ffmpeg
if exist "%~dp0ffmpeg\bin\ffmpeg.exe" goto :use_ffmpeg
echo Downloading ffmpeg, about 90 MB, first run only, into the program folder.
call :download "%FF_URL%" "%~dp0ffmpeg.zip" %FF_SHA% || exit /b 1
if exist "%~dp0_unpack" rmdir /s /q "%~dp0_unpack"
mkdir "%~dp0_unpack"
"%TAR%" -xf "%~dp0ffmpeg.zip" -C "%~dp0_unpack" --strip-components 2 "*/bin/ffmpeg.exe" || goto :unpack_failed
if not exist "%~dp0ffmpeg\bin" mkdir "%~dp0ffmpeg\bin"
move /y "%~dp0_unpack\ffmpeg.exe" "%~dp0ffmpeg\bin\ffmpeg.exe" >nul || goto :unpack_failed
rmdir /s /q "%~dp0_unpack"
del "%~dp0ffmpeg.zip"

:use_ffmpeg
set "PATH=%~dp0ffmpeg\bin;%PATH%"
exit /b 0

:unpack_failed
echo Extraction failed. Check disk space and close programs using this folder.
if exist "%~dp0_unpack" rmdir /s /q "%~dp0_unpack"
exit /b 1

rem ---------------- download: url, file, sha256 ----------------
:download
curl -L -f --retry 3 -o "%~2" "%~1" || goto :download_failed
certutil -hashfile "%~2" SHA256 | findstr /i /c:"%~3" >nul || goto :download_failed
exit /b 0

:download_failed
echo Download failed or the file is damaged. Check your internet connection and run again.
if exist "%~2" del "%~2"
exit /b 1
