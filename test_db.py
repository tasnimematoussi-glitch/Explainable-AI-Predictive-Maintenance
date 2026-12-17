import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()                                        # lit le fichier .env
engine = create_engine(os.environ["DATABASE_URL"])   # prépare la connexion
with engine.connect() as conn:                       # ouvre la connexion
    print(conn.execute(text("SELECT version()")).scalar())   # demande sa version à PostgreSQL