from motor.motor_asyncio import AsyncIOMotorClient
import chromadb
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

chroma_client = chromadb.PersistentClient(path="/app/backend/chroma_db")

def get_paper_collection():
    return chroma_client.get_or_create_collection(
        name="research_papers",
        metadata={"description": "Medical research papers embeddings"}
    )
