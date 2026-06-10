import asyncio
import json
from sqlalchemy import desc
from config import SessionLocal, User
from wsManager import manager

def fetchData() -> list:
    db = SessionLocal()
    players = db.query(User).order_by(desc(User.elo_rating)).all()
    ans = [{
        "uid": int(player.uid),
        "name": str(player.name),
        "elo_rating": int(player.elo_rating),
        "is_online": bool(player.is_online),
        "url": str(player.url)
    } for player in players]
    db.close()
    return ans

async def poll():
    print("📡 DB polling started...")
    last = []
    while True:
        try:
            current = fetchData()
            # print(type(current[0]), type(current))
            if json.dumps(current, sort_keys=True) != json.dumps(last, sort_keys=True):
                # print("🔄 Change detected — broadcasting...")
                await manager.broadcast(current)
                last = current
        except Exception as e:
            print(f"❌ {e}")
        
        await asyncio.sleep(1)