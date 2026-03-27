@echo off
chcp 65001 >nul 2>&1
title AgentHub Setup and Run
echo.
echo  ================================================
echo   🤖 AgentHub — Setup and First Run
echo  ================================================
echo.

:: Navigate to project root
cd /d "%~dp0"

:: Check Python
where python >nul 2>&1
if %errorlevel% neq 0 (
    where python3 >nul 2>&1
    if %errorlevel% neq 0 (
        echo  ❌ Python not found! Please install Python 3.10+
        echo    Download: https://www.python.org/downloads/
        pause
        exit /b 1
    )
    set PYTHON=python3
) else (
    set PYTHON=python
)

:: Install backend dependencies
echo  📦 Installing backend dependencies...
cd backend
python -c "import fastapi" >nul 2>&1
if %errorlevel% neq 0 (
    echo  📦 Installing backend dependencies...
    echo  🔄 Using advanced installation script...
    cd ..
    python install_deps.py
    if %errorlevel% neq 0 (
        echo  ❌ Advanced installation failed
        echo  💡 Tip: Install Microsoft C++ Build Tools if compilation errors persist
        echo     Visit: https://visualstudio.microsoft.com/visual-cpp-build-tools/
    )
) else (
    echo  ✅ Dependencies already installed
)
cd ..

:: Build frontend if needed
if not exist "frontend\dist\index.html" (
    echo  🔨 Building frontend...
    cd frontend
    call npm install --silent 2>nul
    call npm run build 2>nul
    cd ..
)

if exist "frontend\dist\index.html" (
    echo  ✅ Frontend ready
) else (
    echo  ⚠️  Using fallback UI
)

:: Copy .env if not exists
if not exist ".env" (
    if exist ".env.example" (
        copy .env.example .env >nul
        echo  📝 Created .env (edit to add API keys^)
    )
)

:: Start server
echo.
echo  🚀 Starting AgentHub Server...
echo  📡 API: http://localhost:8000/api/docs
echo  🌐 Frontend: http://localhost:8000
echo  ⌨️  Press Ctrl+C to stop
echo.

:: Auto-open browser after 3 seconds
start /b cmd /c "timeout /t 3 /nobreak >nul && start http://localhost:8000"

:: Start server
cd backend
%PYTHON% -m app.main