from fastapi import FastAPI
from app.api import users, chat, extract

from app.database import Base, engine
# 初始化创建表，如果不存在则创建
# from app.models import user, conversation

from pathlib import Path

Path("./data").mkdir(parents=True, exist_ok=True)

Base.metadata.create_all(bind = engine)

app = FastAPI(
    title="Agent Backend API",
    description="用户管理服务",
    version="1.0.10"
)
app.include_router(users.router)
app.include_router(chat.router)
app.include_router(extract.router)

@app.get("/")
def read_root():
    return {"Hello": "World"}