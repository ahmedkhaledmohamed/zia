from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routes import health, assist, users, households

app = FastAPI(title="Parenting Assistant API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"], allow_credentials=True
)

app.include_router(health.router, prefix="/v1")
app.include_router(users.router, prefix="/v1")
app.include_router(households.router, prefix="/v1")
app.include_router(assist.router, prefix="/v1")
