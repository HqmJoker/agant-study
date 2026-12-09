from fastapi import FastAPI
from app.routers import users

from app.database import Base, engine
from app.models import user # 如果没有user表，会自动创建user表

from pathlib import Path

Path("./data").mkdir(exist_ok = True)

Base.metadata.create_all(bind = engine)

app = FastAPI(
    title="Agent Backend API",
    description="用户管理服务",
    version="1.0.0"
)
app.include_router(users.router)

@app.get("/")
def read_root():
    return {"Hello": "World"}