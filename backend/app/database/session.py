
from sqlalchemy.orm import sessionmaker

from app.database.connections import mysql_engine

SessionLocal = sessionmaker(
    bind=mysql_engine,
    autoflush=False,
    autocommit=False
)


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
