@echo off
setlocal
cd /d "%~dp0"
if exist C:\msys64\ucrt64\bin\g++.exe set "PATH=C:\msys64\ucrt64\bin;%PATH%"
where g++ >nul 2>nul
if errorlevel 1 (
  echo GCC not found. Install MSYS2 UCRT64 GCC or put a 64-bit GCC with OpenMP on PATH.
  exit /b 1
)
echo Building CP13-XA2 native solver with GCC and OpenMP...
g++ -O3 -std=c++20 -fopenmp -ffp-contract=off -march=native -Wall -Wextra -static native\cp13xa2.cpp -o native\cp13xa2.exe
if errorlevel 1 exit /b 1
native\cp13xa2.exe selftest
if errorlevel 1 exit /b 1
echo Build complete: native\cp13xa2.exe
endlocal
