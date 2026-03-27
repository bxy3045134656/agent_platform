@echo off
chcp 65001 >nul 2>&1
title AgentHub - Simple Start
echo.
echo  ================================================
echo           🤖 AgentHub - Quick Start
echo  ================================================
echo.

:: Navigate to project root
cd /d "%~dp0"

:: Check Python
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo  ❌ Python not found! Please install Python 3.10+
    echo    Download: https://www.python.org/downloads/
    pause
    exit /b 1
)

:: Check Node.js
where node >nul 2>&1
if %errorlevel% neq 0 (
    echo  ⚠️  Node.js not found! Please install Node.js for full functionality
    echo    Download: https://nodejs.org/
    pause
    exit /b 1
)

echo  🎯 Starting AgentHub in development mode...
echo.
echo  📡 Backend: http://localhost:8001
echo  🌐 Frontend: http://localhost:5173
echo  🔄 Auto-refresh enabled
echo.

:: Start backend server in background
echo Starting backend server...
start "AgentHub Backend" cmd /c "cd /d %~dp0 && cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload --log-level info"

:: Wait a moment for backend to start
timeout /t 5 /nobreak >nul

:: Start frontend development server
echo Starting frontend server...
start "AgentHub Frontend" cmd /c "cd /d %~dp0 && cd frontend && npm install && npm run dev"

:: Open browser automatically
echo Opening browser...
start http://localhost:5173

echo.
echo  🚀 AgentHub is starting!
echo  Backend server will be available at: http://localhost:8001
echo  Frontend will be available at: http://localhost:5173
echo.
echo  💡 Tip: Both applications are now running. You can close this window.
echo      The servers will continue running in their respective windows.
echo.
pause