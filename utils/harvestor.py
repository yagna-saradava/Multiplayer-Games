import logging
from pathlib import Path
import pymongo
import sqlalchemy
from sqlalchemy.orm import declarative_base
import csv
import aiohttp
import asyncio
from sqlalchemy.orm.session import sessionmaker
from facial_recognition_module import get_face_encoding
from datetime import datetime, timezone
import time
import hashlib

Base = declarative_base()
SEMAPHORE = asyncio.Semaphore(30)
class User(Base):
	__tablename__ = "users"
	uid = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
	name = sqlalchemy.Column(sqlalchemy.String(50), nullable=False)
	elo_rating = sqlalchemy.Column(sqlalchemy.Integer, default=1200)
	is_online = sqlalchemy.Column(sqlalchemy.Boolean, default=False)
	url = sqlalchemy.Column(sqlalchemy.String(100), nullable=False)

logging.basicConfig(
	level=logging.INFO,
	format="%(asctime)s [%(levelname)s] %(message)s",
	datefmt="%Y-%m-%d %H:%M:%S"
)
log = logging.getLogger(__name__)

def getSQLConnection():
	SQL_URL = "mysql+pymysql://avnadmin:AVNS_v5oeK0WD3-bN449iA0E@user-website-data-yagnasaradava-62ab.a.aivencloud.com:23092/defaultdb"
	engine = sqlalchemy.create_engine(
		SQL_URL,
		pool_size=50,
		pool_recycle=2000
	)
	return engine

def getMongoConnection() -> pymongo.collection.Collection:
	MONGO_URL = "mongodb+srv://yagnasaradava_db_user:ISS_Project2026@cluster0.ubszu1l.mongodb.net/?appName=Cluster0"
	mongoClient = pymongo.MongoClient(MONGO_URL)

	mongoClient["game_db"]["profile_images"].create_index("uid", unique=True)
	return mongoClient["game_db"]["profile_images"]

async def fetchImage(session: aiohttp.ClientSession, row: dict[str,str]):
	path = f"https://{row["website_url"]}/images/pfp.jpg"

	async with SEMAPHORE:
		try:
			async with session.get(path, timeout=aiohttp.ClientTimeout(total=10)) as resp:
				resp.raise_for_status()
				return await resp.read()
		except aiohttp.ServerTimeoutError:
			log.error(f"{row["uid"]}: Connection Timeout for {row["website_url"]}")
		except aiohttp.ClientConnectionError as ex:
			log.error(f"{row["uid"]}: Connection error for {row["website_url"]}: {ex}")
		except aiohttp.ClientResponseError as ex:
			log.error(f"{row["uid"]}: {ex}")
		except aiohttp.ClientError as ex:
			log.error(f"{row["uid"]}: Request failed for {row["website_url"]}: {ex}")

	return None

def updateSQL(engine: sqlalchemy.engine.base.Engine, SessionLocal: sessionmaker, row: dict[str,str]):
	Base.metadata.create_all(bind=engine)
	mappings = {
		"uid": row["uid"],
		"name": row["name"],
		"elo_rating": 1200,
		"is_online": False,
		"url": row["website_url"],
	}

	with SessionLocal() as session:
		stmt = sqlalchemy.dialects.mysql.insert(User).values(**mappings)
		upsertStmt = stmt.on_duplicate_key_update(
			uid=stmt.inserted.uid,
			name=stmt.inserted.name,
			url=stmt.inserted.url
		)
		session.execute(upsertStmt)
		session.commit()

def updateMongo(client: pymongo.collection.Collection, imageBytes: bytes, row: dict[str,str]) -> list | str:
	# first check using image hash whether the image is changed or not
	imageHash = hashlib.sha512(imageBytes).hexdigest()
	exists = client.find_one({"uid": row["uid"]}, {"imageHash": 1})
	if exists and exists.get("imageHash") == imageHash:
		log.info(f"{row["uid"]}: Image unchanged, skipping MongoDB update")
		return "UNCHANGED"
	
	encoded = get_face_encoding(imageBytes)
	encodedList = encoded.tolist() if encoded is not None else None

	client.update_one({"uid": row["uid"]}, {
			"$set": {
				"uid": row["uid"],
				"encoding": encodedList,
				"imageHash": imageHash,
				"updateTime": datetime.now(tz=timezone.utc)
			}
		}, upsert=True
	)

	return encodedList

async def processStudent(session: aiohttp.ClientSession, row: dict[str,str], sqlEngine: sqlalchemy.engine.base.Engine, SessionLocal: sessionmaker, mongoColl: pymongo.collection.Collection) -> str:
	imageBytes = await fetchImage(session, row)
	if imageBytes is None:
		return "FETCH_ERROR"
	
	log.info(f"{row["uid"]}: Image fetched successfully from https://{row["website_url"]}/images/pfp.jpg")

	# run updateMnogo in thread
	loop = asyncio.get_event_loop()
	encoded = await loop.run_in_executor(None, updateMongo, mongoColl, imageBytes, row)
	if encoded == "UNCHANGED":
		return "UNCHANGED"
	
	# same with SQL - run in thread
	await loop.run_in_executor(None, updateSQL, sqlEngine, SessionLocal, row)

	# check if face not detected in image
	if encoded is None:
		log.error(f"{row["uid"]}: No face detected in image found at https://{row["website_url"]}/images/pfp.jpg - Encoding stored as None")
		return "NO_FACE"
	
	return "OK"

async def main():
	csv_path = Path("batch_data.csv")
	sqlEngine = getSQLConnection()
	mongoColl = getMongoConnection()
	SessionLocal = sessionmaker(bind=sqlEngine)

	# Read CSV File and store it in dictionary
	with open(csv_path, "r", newline="", encoding="utf-8") as f:
		data = list(csv.DictReader(f))
	log.info(f"Successfully loaded data from {csv_path}\n")

	startTime = time.perf_counter()

	# errorImageFetch = []
	# errorDetectFace = []
	# # Process each row i.e. each student
	# for row in data:
	# 	print("==============")
	# 	print(f"* {row["uid"]} *")
	# 	print("==============")

	# 	# Fetch Image
	# 	message = fetchImage(row["website_url"])
	# 	if message != None:
	# 		log.info(f"Image fetched successfully from https://{row["website_url"]}/images/pfp.jpg")

	# 		# Update SQL
	# 		updateSQL(sqlEngine, SessionLocal, row)
	# 		log.info(f"Successfully updated SQL database")

	# 		# Update Mongo Encoding
	# 		encoded = updateMongo(mongoColl, message, row)
	# 		if encoded is None:
	# 			log.error(f"No face detected in image found at https://{row["website_url"]}/images/pfp.jpg - Encoding stored as None")
	# 			errorDetectFace.append(row["uid"])
	# 		else:
	# 			log.info(f"Successfully updated face encoding in MongoDB")
	# 	else:
	# 		errorImageFetch.append(row["uid"])
	
	# Process all students simultaneously
	async with aiohttp.ClientSession() as session:
		tasks = [processStudent(session, row, sqlEngine, SessionLocal, mongoColl) for row in data]
		results = await asyncio.gather(*tasks)
	
	# log results
	counts = {"OK":0, "UNCHANGED":0, "FETCH_ERROR":0, "NO_FACE":0}
	for result in results:
		counts[result] += 1
	
	completeTime = time.perf_counter()
	print()
	log.info(f"Successfully processed: {counts["OK"]} students")
	log.info(f"Unchanged (Skipped): {counts["UNCHANGED"]} students")
	log.info(f"Error fetching image: {counts["FETCH_ERROR"]} students")
	log.info(f"No face detected in image: {counts["NO_FACE"]} students")
	log.info(f"Total Run Time of harvestor: {completeTime-startTime:.4f} seconds")

if __name__ == "__main__":
	asyncio.run(main())