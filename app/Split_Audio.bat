@echo off
chcp 65001 >nul
setlocal DisableDelayedExpansion

rem 조각 길이(초). 256kbps 기준 840초 = 약 27MB
set "SEC=840"

if exist "%~dp0ffmpeg_path.txt" for /f "usebackq delims=" %%F in ("%~dp0ffmpeg_path.txt") do if exist "%%F\ffmpeg.exe" set "PATH=%%F;%PATH%"
where ffmpeg >nul 2>nul && goto :start
if exist "%~dp0ffmpeg\bin\ffmpeg.exe" set "PATH=%~dp0ffmpeg\bin;%PATH%"
if exist "C:\ffmpeg\bin\ffmpeg.exe" set "PATH=C:\ffmpeg\bin;%PATH%"
if exist "C:\Program Files\ffmpeg\bin\ffmpeg.exe" set "PATH=C:\Program Files\ffmpeg\bin;%PATH%"
where ffmpeg >nul 2>nul && goto :start
call "%~dp0setup_tools.bat" ffmpeg && goto :start
echo ffmpeg was not found.
pause
exit /b 1

:start
if not "%~1"=="" goto :loop
echo Drag audio files onto this bat file.
pause
exit /b 1

:loop
if "%~1"=="" goto :done
set "SRC=%~f1"
set "OUT=%~dpn1_split"
echo.
echo Splitting: "%~nx1"
if not exist "%OUT%" mkdir "%OUT%"
pushd "%OUT%" || goto :fail
del /q "%~n1_0??.m4a" 0??.m4a >nul 2>nul
ffmpeg -hide_banner -v error -stats -y -i "%SRC%" -map 0:a:0 -c:a aac -b:a 256k -f segment -segment_time %SEC% -segment_start_number 1 -reset_timestamps 1 "%%03d.m4a"
if errorlevel 1 echo Failed: "%~nx1"
for %%F in (0??.m4a) do ren "%%F" "%~n1_%%F"
popd
echo Saved to: "%OUT%"
shift
goto :loop

:fail
echo Cannot create folder: "%OUT%"
shift
goto :loop

:done
echo.
pause
