from fastapi import FastAPI, WebSocket, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.api.v1.api import api_router
import os

app = FastAPI(
    title="INTJ Mentor API",
    description="INTJ 人生导师 API",
    version="1.0.0"
)

# 允许所有 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录 (用于测试页面)
static_path = os.path.join(os.path.dirname(__file__), "..", "static")
if not os.path.exists(static_path):
    os.makedirs(static_path)
app.mount("/static", StaticFiles(directory=static_path), name="static")

# 注册 API 路由
app.include_router(api_router, prefix="/api/v1")

@app.websocket("/ws_debug")
async def debug_websocket(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_text("Debug WebSocket Connected!")
    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_text(f"Echo: {data}")
    except Exception as e:
        print(f"WebSocket Error: {e}")

@app.get("/")
def read_root():
    return {"message": "INTJ Mentor API is running"}

@app.get("/health")
def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "service": "INTJ Mentor API",
        "version": "1.0.0"
    }

@app.get("/audio/{filename}")
async def get_audio(filename: str):
    """获取音频文件"""
    audio_path = os.path.join("audio_cache", filename)

    if not os.path.exists(audio_path):
        raise HTTPException(status_code=404, detail="音频文件不存在")

    return FileResponse(
        audio_path,
        media_type="audio/mpeg",
        filename=filename
    )
