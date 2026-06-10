import numpy as np
from utils.facial_recognition_module import get_face_encoding
from fastapi import HTTPException, Depends, APIRouter, Request, Response
from sqlalchemy.orm import Session

from config import faceCollection, getDB, User

# donot use the same function from facial_recognition_module - searchs brute-force so O(N)
# instead use vector search - this function so O(logN)
def find_closest_match(imageBytes: bytes, db = Depends(getDB)):
    encoded = get_face_encoding(imageBytes)
    encodedList = encoded.tolist() if encoded is not None else None

    if encodedList is None:
        return None

    results = faceCollection.aggregate([{
        "$vectorSearch": {
            "index": "encoding_index",
            "path": "encoding",
            "queryVector": encodedList,
            "numCandidates": 50,
            "limit": 1
        }}, {
            "$project": {
                "_id": 0,
                "uid": 1,
                "score": {"$meta": "vectorSearchScore"}
            }
        }
    ])

    result = next(results, None)

    # result of vector search for eucleadian is stored as:
    # atlas_score = 1 / (1 + (eucledian score(b/w 0 to 1))^2)
    # so atlas_cutoff = 1 / (1 + (eucledian cutoff)^2) = 1/(1+.5^2) = .8
    if result and result["score"]>=0.80:
        actualDist = np.sqrt((1/result["score"]) - 1)
        print(f"✅ Identity Verified with dist={actualDist}")
        del result["score"]
		
        rowInSQL = db.query(User).filter(User.uid == result["uid"]).first()
        print(f"Welcome, {rowInSQL.name}!!")
        result["name"] = rowInSQL.name
		
        return result   # returns {'name':... , 'uid':...}
	
    return None

router = APIRouter()

@router.post("/api/login")
async def processLogin(request: Request, response: Response, db=Depends(getDB)):
	imageBytes = await request.body()
	if not imageBytes:
		return {"success": False, "error": "No image recieved"}
	
	matched = find_closest_match(imageBytes, db)
	if matched is None:
		return {"success": False, "error": "No face detected"}
	
	uid = matched.get("uid")
	name = matched.get("name")

	rowInSQL = db.query(User).filter(User.uid == uid).first()
	if rowInSQL:
		rowInSQL.is_online = True
		db.commit()
	
	# to prevent opening new login page if user opens same site in same browser window
	response.set_cookie(
		key="session_user_id",
		value=str(name),
		path="/",
		httponly=True,
		samesite="lax"
	)
	
	matched["success"] = True
	return matched

@router.post("/api/logout")
def execLogOut(request: Request, response: Response, db=Depends(getDB)):
	activeSessionName = request.cookies.get("session_user_id")
	if activeSessionName:
		# update SQL - set to offline again
		SQLRow = db.query(User).filter(User.name == str(activeSessionName)).first()
		if SQLRow:
			SQLRow.is_online = False
			db.commit()
	
	response.delete_cookie("session_user_id", path="/")
	return {"status": "Logged Out"}