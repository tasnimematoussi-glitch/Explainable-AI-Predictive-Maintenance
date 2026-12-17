import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()                                        # read DATABASE_URL from .env
engine = create_engine(os.environ["DATABASE_URL"])   # connection to PostgreSQL
SessionLocal = sessionmaker(bind=engine)             # factory of "work sessions"


class Base(DeclarativeBase):                         # parent of all our tables
    pass