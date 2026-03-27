@echo off
chcp 65001 >nul 2>&1
title Stop AgentHub Servers
echo.
echo  ================================================
echo   🛑 Stopping AgentHub Servers
echo  ================================================
echo.

echo  🗑️  Stopping Python processes (backend server)...
taskkill /f /im python.exe /fi "WINDOWTITLE eq AgentHub Backend"
if %errorlevel% neq 0 (
    echo  ⚠️  No backend server found or failed to stop
)

echo.
echo  🗑️  Stopping Node processes (frontend server)...
taskkill /f /im node.exe /fi "WINDOWTITLE eq AgentHub Frontend"
if %errorlevel% neq 0 (
    echo  ⚠️  No frontend server found or failed to stop
)

echo.
echo  🗑️  Stopping uvicorn processes...
taskkill /f /im python.exe /fi "IMAGENAME eq uvicorn*"
if %errorlevel% neq 0 (
    echo  ⚠️  No uvicorn processes found
)

echo.
echo  ✅ Server processes stopped
echo  💡 Note: You may need to close this window and the server windows manually if they're still open
pause