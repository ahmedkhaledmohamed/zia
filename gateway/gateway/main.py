from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routes import health, assist

app = FastAPI(title="Parenting Assistant API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"], allow_credentials=True
)

app.include_router(health.router, prefix="/v1")
app.include_router(assist.router, prefix="/v1")
