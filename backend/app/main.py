"""AgentHub — Multi-Agent Collaboration Platform"""
import os
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.routes import router


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="多智能体协作平台 — 让AI团队为你工作",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Vite default port
        "http://localhost:3000",  # Common frontend port
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        # Add your production domain here when deploying
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# API routes
app.include_router(router)

# Serve frontend
FRONTEND_DIR = Path(__file__).parent.parent.parent / "frontend" / "dist"

if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        file_path = FRONTEND_DIR / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))
else:
    # Fallback: serve a basic HTML page
    @app.get("/")
    async def root():
        return HTMLResponse("""
        <!DOCTYPE html>
        <html>
        <head><title>AgentHub</title></head>
        <body style="background:#0a0a0f;color:#e8e8f0;font-family:sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;margin:0">
            <div style="text-align:center">
                <h1>🤖 AgentHub</h1>
                <p>多智能体协作平台</p>
                <p style="color:#888">API 运行中 · 访问 <a href="/api/docs" style="color:#4a6aff">/api/docs</a> 查看API文档</p>
                <p style="color:#666;font-size:12px;margin-top:20px">构建前端: cd frontend && npm run build</p>
            </div>
        </body>
        </html>
        """)


@app.on_event("startup")
async def startup():
    print(f"AgentHub v{settings.APP_VERSION} starting...")
    print(f"API docs: http://localhost:8000/api/docs")
    print(f"Frontend: http://localhost:8000")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
