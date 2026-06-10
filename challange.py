from fastapi import APIRouter, WebSocket

from config import active_connections

router = APIRouter()

@router.websocket("/ws/challange")
async def handleChallange(websocket: WebSocket):
    await websocket.accept()
    currentUser = websocket.cookies.get("session_user_id")
    
    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")
            targetUser = None
            targetWebsocket = None

            if msg_type == "send_challange":
                targetUser = data.get("targetUser")
                targetWebsocket = active_connections.get(targetUser)

                if targetWebsocket is not None:
                    await targetWebsocket.send_json({
                        "type": "receive_challange",
                        "challanger": currentUser,
                        "question": data.get("question"),
                        "options": data.get("options")
                    })
            elif msg_type == "send_answer":
                targetUser = data.get("targetUser")
                targetWebsocket = active_connections.get(targetUser)

                if targetWebsocket is not None:
                    await targetWebsocket.send_json({
                        "type": "receive_answers",
                        "answerer": currentUser,
                        "chosenAnswer": data.get("answer")
                    })
    except Exception as e:
        print(f"Warning: {e} [Page refreshed or closed]")