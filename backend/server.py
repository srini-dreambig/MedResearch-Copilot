from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime, timezone

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI(title="Medical Research Copilot API", version="2.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and include all route modules
from routes.auth import router as auth_router
from routes.chat import router as chat_router
from routes.papers import router as papers_router
from routes.alerts import router as alerts_router
from routes.graph import router as graph_router
from routes.workspace import router as workspace_router

app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(papers_router)
app.include_router(alerts_router)
app.include_router(graph_router)
app.include_router(workspace_router)


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.get("/api/")
async def root():
    return {"name": "Medical Research Copilot API", "version": "2.0.0"}


# DB lifecycle
from db import client

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
