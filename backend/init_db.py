from database import Base, SessionLocal, engine
from models import Machine

Base.metadata.create_all(engine)         # create the tables (if they don't exist yet)

with SessionLocal() as db:
    if db.query(Machine).count() == 0:   # add the 24 machines only once
        types = ["L"] * 14 + ["M"] * 7 + ["H"] * 3   # same mix as the dataset (60/30/10 %)
        for i, t in enumerate(types, start=1):
            db.add(Machine(id=f"M-{i:02d}", product_type=t))
        db.commit()                      # save in PostgreSQL
    print(db.query(Machine).count(), "machines in the database")