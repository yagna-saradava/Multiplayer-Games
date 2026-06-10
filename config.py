from pymongo import MongoClient
from sqlalchemy import create_engine, Column, String, Boolean, Integer
from sqlalchemy.orm import declarative_base, sessionmaker

SQL_URL = "mysql+pymysql://avnadmin:AVNS_v5oeK0WD3-bN449iA0E@user-website-data-yagnasaradava-62ab.a.aivencloud.com:23092/defaultdb"
engine = create_engine(SQL_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
	__tablename__ = "users"
	uid = Column(Integer, primary_key=True, autoincrement=True)
	name = Column(String(50), nullable=False)
	elo_rating = Column(Integer, default=1200)
	is_online = Column(Boolean, default=False)
	url = Column(String(100), nullable=False)

def getDB():
	db = SessionLocal()
	try:
		yield db
	finally:
		db.close()

MONGO_URL = "mongodb+srv://yagnasaradava_db_user:ISS_Project2026@cluster0.ubszu1l.mongodb.net/?appName=Cluster0"
mongoClient = MongoClient(MONGO_URL)
mongoDB = mongoClient["game_db"]
faceCollection = mongoDB["profile_images"]

active_connections = {}