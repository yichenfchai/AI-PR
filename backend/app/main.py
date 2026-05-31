from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers.review import router
from app.config import Config

config = Config()
app = FastAPI(title="AI PR Review", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok", "version": "2.0.0"}
