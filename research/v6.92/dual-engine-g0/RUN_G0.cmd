@echo off
setlocal
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\Programs\Python\Python310\python.exe"
if not exist "%PY%" set "PY=python"
echo ==== G0 CPU/GPU DUAL ENGINE ====
"%PY%" -m unittest -v
if errorlevel 1 exit /b 10
echo ==== AUTO BACKEND / CPU BASELINE ====
"%PY%" engine.py --backend auto --scenarios 4096 --actions 32 --verify-parity
if errorlevel 1 exit /b 20
echo ==== CUDA REQUIRED TEST ====
"%PY%" engine.py --backend cuda --scenarios 4096 --actions 32 --verify-parity
if errorlevel 1 (
  echo G0_CUDA_TEST_NOT_PASSED. See CUDA status above. CPU baseline remains separate.
  exit /b 30
)
echo G0_CPU_GPU_PARITY_PASS
exit /b 0
