#!/bin/bash
set -e

echo ""
echo " ╔════════════════════════════════════════════════╗"
echo " ║  🤖 AgentHub — Multi-Agent Collaboration      ║"
echo " ╚════════════════════════════════════════════════╝"
echo ""

cd "$(dirname "$0")"

# Detect Python
if command -v python3 &>/dev/null; then
    PYTHON=python3
elif command -v python &>/dev/null; then
    PYTHON=python
else
    echo " ❌ Python not found! Install Python 3.10+"
    exit 1
fi
echo " 🐍 $($PYTHON --version)"

# Detect Node
if command -v node &>/dev/null; then
    echo " 📦 Node.js $(node --version)"
    HAS_NODE=1
else
    HAS_NODE=0
fi

# Install backend deps
echo ""
echo " 📦 Installing backend dependencies..."
cd backend
$PYTHON -m pip install -r requirements.txt --quiet --disable-pip-version-check 2>/dev/null || \
$PYTHON -m pip install -r requirements.txt --quiet --break-system-packages --disable-pip-version-check 2>/dev/null
cd ..

# Build frontend if needed
if [ ! -f "frontend/dist/index.html" ] && [ "$HAS_NODE" = "1" ]; then
    echo " 🔨 Building frontend..."
    cd frontend
    npm install --silent 2>/dev/null
    npm run build 2>/dev/null
    cd ..
fi

if [ -f "frontend/dist/index.html" ]; then
    echo " ✅ Frontend ready"
else
    echo " ⚠️  Using fallback UI"
fi

# Copy .env if not exists
[ ! -f ".env" ] && [ -f ".env.example" ] && cp .env.example .env && echo " 📝 Created .env (edit to add API keys)"

# Auto-open browser
open_browser() {
    sleep 2
    if command -v xdg-open &>/dev/null; then
        xdg-open "http://localhost:8000" 2>/dev/null
    elif command -v open &>/dev/null; then
        open "http://localhost:8000" 2>/dev/null
    fi
}
open_browser &

# Start server
echo ""
echo " 🚀 Starting AgentHub..."
echo " 📡 API:     http://localhost:8000/docs"
echo " 🌐 Web UI:  http://localhost:8000"
echo " ⌨️  Ctrl+C to stop"
echo ""
cd backend
$PYTHON -m app.main
