"""银海平台 FastAPI 入口"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.config import settings
from app.api import routes
from app.database import init_db
import os


app = FastAPI(
    title="银海 - 老年人智慧生活服务平台",
    version="0.1.0",
    description="基于大模型多智能体协同与认知自适应的适老化智慧生活服务平台",
)


@app.on_event("startup")
async def on_startup():
    await init_db()


app.include_router(routes.router, prefix="/api/v1")

# 静态前端（适老化页面）
STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", response_class=FileResponse)
async def index():
    return os.path.join(STATIC_DIR, "index.html")


@app.get("/health")
async def health():
    return {"status": "ok", "project": "银海", "version": "0.1.0"}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": f"服务器内部错误: {str(exc)}"},
    )
