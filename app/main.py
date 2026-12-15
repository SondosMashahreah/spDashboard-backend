from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import APP_NAME, FRONTEND_URL
from app.api.v1.router import api_router

app = FastAPI(
    title=APP_NAME,
    version="0.1.0",
    description="spDashboard Backend API"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(
    api_router,
    prefix="/api/v1"
)


@app.get("/")
def root():
    return {
        "message": "Welcome to spDashboard API"
    }