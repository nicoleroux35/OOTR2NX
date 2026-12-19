@echo off
setlocal
set "HERE=%~dp0"
set "PY_EXE="
set "PY_ARGS="
if exist "%HERE%payload\python-win\python.exe" set "PY_EXE=%HERE%payload\python-win\python.exe"
if not defined PY_EXE if exist "%LOCALAPPDATA%\Python\bin\python.exe" set "PY_EXE=%LOCALAPPDATA%\Python\bin\python.exe"
if not defined PY_EXE if exist "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" set "PY_EXE=%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe"
if not defined PY_EXE if exist "%LOCALAPPDATA%\Programs\Python\Python314\python.exe" set "PY_EXE=%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
if not defined PY_EXE if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PY_EXE=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if not defined PY_EXE if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY_EXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY_EXE if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PY_EXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if not defined PY_EXE if exist "C:\Python314\python.exe" set "PY_EXE=C:\Python314\python.exe"
if not defined PY_EXE (
  where py >nul 2>nul && set "PY_EXE=py" && set "PY_ARGS=-3"
)
if not defined PY_EXE (
  python -c "import sys" >nul 2>nul && set "PY_EXE=python"
)
if not defined PY_EXE (
  echo Python 3 was not found. The portable package should provide payload\python-win\python.exe.
  pause
  exit /b 1
)
"%PY_EXE%" %PY_ARGS% "%HERE%o2n_auto.py" %*
if errorlevel 1 pause
