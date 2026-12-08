@echo off
chcp 65001 >nul
rem ============================================================
rem  GDB 转 MDB 小工具 - 一键运行
rem  自动找 ArcMap 自带的 Python 2.7 来运行 GDB_to_MDB.py
rem  如果下面列的路径都找不到, 请把 set PY= 改成你电脑上的实际路径
rem  例如: set PY=C:\Python27\ArcGIS10.8\python.exe
rem ============================================================
cd /d "%~dp0"

set PY=
if exist "C:\Python27\ArcGIS10.8\python.exe" set PY=C:\Python27\ArcGIS10.8\python.exe
if exist "C:\Python27\ArcGIS10.7\python.exe" set PY=C:\Python27\ArcGIS10.7\python.exe
if exist "C:\Python27\ArcGIS10.6\python.exe" set PY=C:\Python27\ArcGIS10.6\python.exe
if exist "C:\Python27\ArcGIS10.5\python.exe" set PY=C:\Python27\ArcGIS10.5\python.exe
if exist "C:\Python27\ArcGIS10.4\python.exe" set PY=C:\Python27\ArcGIS10.4\python.exe
if exist "C:\Python27\ArcGIS10.3\python.exe" set PY=C:\Python27\ArcGIS10.3\python.exe
if exist "C:\Python27\ArcGIS10.2\python.exe" set PY=C:\Python27\ArcGIS10.2\python.exe

if "%PY%"=="" (
  echo 找不到 ArcMap 自带的 Python, 请右键编辑本 bat,
  echo 把 set PY= 改成你电脑上的实际路径, 例如:
  echo   set PY=C:\Python27\ArcGIS10.8\python.exe
  echo.
  pause
  exit /b 1
)

echo 用 %PY% 运行工具...
"%PY%" "%~dp0GDB_to_MDB.py"
if errorlevel 1 (
  echo.
  echo 工具退出, 错误码 %errorlevel%, 请看上面的提示。
  pause
)
