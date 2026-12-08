from fastapi import FastAPI
from app.routers import users

app = FastAPI(
    title="Agent Backend API",
    description="用户管理服务",
    version="1.0.0"
)
app.include_router(users.router)

@app.get("/")
def read_root():
    return {"Hello": "World"}