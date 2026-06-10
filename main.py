from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, Cookie
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import asyncio
from contextlib import asynccontextmanager
from typing import Annotated

from wsManager import manager
from poller import poll, fetchData
from routes.auth import router as auth_router
from challange import router as challange_router
from config import SessionLocal, User, active_connections

@asynccontextmanager
async def lifespan(app: FastAPI):
	task = asyncio.create_task(poll())
	yield
	task.cancel()
	try:
		await task
	except asyncio.CancelledError:
		print("🛑 Poll loop stopped")

app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
	# allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
app.include_router(auth_router)
app.include_router(challange_router)

@app.get("/")
def checkActiveSession(request: Request):
	activeSessionUID = request.cookies.get("session_user_id")
	if activeSessionUID:
		return RedirectResponse(url="/static/arena.html")
	return RedirectResponse(url="/static/login.html")

@app.websocket("/ws")
async def websocketHandler(websocket: WebSocket):
	userName = websocket.cookies.get("session_user_id")
	await manager.connect(websocket)
	if userName:
		active_connections[userName] = websocket	# on connect add user to set
		print(active_connections)
		db = SessionLocal()
		try:
			user = db.query(User).filter(User.name == userName).first()
			user.is_online = True
			db.commit()
		except Exception:
			pass
		finally:
			db.close()

	try:
		await websocket.send_json({
			"type": "update",
			"data": fetchData()
		})
		while True:
			await websocket.receive_text()
	except WebSocketDisconnect:
		await manager.disconnect(websocket)

		if userName:
			active_connections.pop(userName, None)	# discard user from set on disconnect then wait for sometime wether connects websocket again or not do not directly toggle offline
			await asyncio.sleep(3)

			# since arena and leaderboard uses same websocket, if user goes from arena to leaderboard then leaving arena would discard the user from set but loading leaderboard would again add user to set and if then after user is not in set that means user is neither in arena nor leaderboard then only toggle user to offline
			if userName not in active_connections:
				db = SessionLocal()
				try:
					user = db.query(User).filter(User.name == userName).first()
					user.is_online = False
					db.commit()
				except Exception:
					pass
				finally:
					db.close()

@app.get("/api/me")
def getCurrentUser(session_user_id: Annotated[str | None, Cookie()] = None):
	if not session_user_id:
		return {"logged_in": False}
	else:
		return {"logged_in": True, "username": session_user_id}

app.mount("/static", StaticFiles(directory="static"), name="static")