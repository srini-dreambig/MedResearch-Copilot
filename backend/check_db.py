import asyncio
from db import db

async def check():
    papers = await db.papers.count_documents({})
    entities = await db.entities.count_documents({})
    rels = await db.relationships.count_documents({})
    users = await db.users.count_documents({})
    print(f"Papers: {papers}")
    print(f"Entities: {entities}")
    print(f"Relationships: {rels}")
    print(f"Users: {users}")

    pipeline = [{"$group": {"_id": "$source", "count": {"$sum": 1}}}]
    sources = await db.papers.aggregate(pipeline).to_list(10)
    for s in sources:
        print(f"  {s['_id']}: {s['count']}")

    # Check embedded papers
    embedded = await db.papers.count_documents({"embedded": True})
    print(f"Embedded in ChromaDB: {embedded}")

asyncio.run(check())
