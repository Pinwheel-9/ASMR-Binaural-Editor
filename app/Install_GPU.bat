@echo off
chcp 65001 >nul
cd /d "%~dp0"
call "%~dp0setup_tools.bat" python || (pause & exit /b 1)
where curl >nul 2>nul || (echo curl is required. & pause & exit /b 1)
echo Downloading files for NVIDIA GPUs. Several GB in total, this takes a while.
echo Close the editor before continuing.
pause

set M=sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17
if exist "models\g.tar.bz2" if exist "models\%M%" rmdir /s /q "models\%M%"
if not exist "models\%M%\model.onnx" (
    echo Downloading the GPU speech model, about 1 GB
    if not exist models mkdir models
    call "%~dp0setup_tools.bat" download "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/%M%.tar.bz2" "%~dp0models\g.tar.bz2" f6b2a72ebcb1ac7a764d4cfccd886e6bcb2a95c4657c2199d0ba95ed4b9ea71a || (pause & exit /b 1)
    "%PY%" -c "import tarfile; tarfile.open('models/g.tar.bz2','r:bz2').extractall('models')" || (pause & exit /b 1)
    del models\g.tar.bz2
)

"%PY%" -m pip install numpy nvidia-cuda-runtime-cu12 nvidia-cublas-cu12==12.9.2.10 nvidia-cufft-cu12 nvidia-cuda-nvrtc-cu12 nvidia-cudnn-cu12 || (pause & exit /b 1)
"%PY%" -m pip uninstall -y sherpa-onnx sherpa-onnx-core sherpa-onnx-bin
"%PY%" -m pip install sherpa-onnx==2.0.4+cuda12.cudnn9 -f https://k2-fsa.github.io/sherpa/onnx/cuda.html || goto :restore

"%PY%" -c "import detect,sys; sys.exit(0 if detect.pick_device({'use_gpu':True},'models')=='cuda' else 1)" || goto :restore
echo GPU setup finished. Start the program with ASMR Binaural Editor.bat.
pause
exit /b 0

:restore
echo GPU setup failed, restoring the CPU version. Please report the error above.
"%PY%" -m pip uninstall -y sherpa-onnx sherpa-onnx-core
"%PY%" -m pip install sherpa-onnx==2.0.4
pause
exit /b 1
