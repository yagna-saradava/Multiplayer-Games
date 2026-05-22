from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import sqlalchemy
from sqlalchemy.orm import declarative_base, sessionmaker, Session

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

app.mount("/static", StaticFiles(directory="static"), name="static")
@app.get("/")
def root():
	return FileResponse("static/leaderboard.html")

engine = sqlalchemy.create_engine("mysql+pymysql://avnadmin:AVNS_v5oeK0WD3-bN449iA0E@user-website-data-yagnasaradava-62ab.a.aivencloud.com:23092/defaultdb")
SessionLocal = sessionmaker(autoflush=False, autocommit=False, bind=engine)
Base = declarative_base()
class User(Base):
	__tablename__ = "users"
	uid = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
	name = sqlalchemy.Column(sqlalchemy.String(50), nullable=False)
	elo_rating = sqlalchemy.Column(sqlalchemy.Integer, default=1200)
	is_online = sqlalchemy.Column(sqlalchemy.Boolean, default=False)
	url = sqlalchemy.Column(sqlalchemy.String(100), nullable=False)

def getDB():
	db = SessionLocal()
	try:
		yield db
	finally:
		db.close()		

@app.get("/api/users")
def getData(db: Session = Depends(getDB)):
	users = db.query(User).all()
	return users