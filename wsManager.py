import json
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.users: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.users.append(websocket)
    
    async def disconnect(self, websocket: WebSocket):
        self.users = [socket for socket in self.users if socket != websocket]

    async def broadcast(self, users: list):
        playload = json.dumps({
            "type": "update",
            "data": users
        })
        for user in self.users:
            try: await user.send_text(playload)
            except Exception: pass

manager = ConnectionManager()