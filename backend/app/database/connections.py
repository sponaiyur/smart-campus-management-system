
import os

from dotenv import load_dotenv
from pymongo import MongoClient
from sqlalchemy import create_engine, URL, text

load_dotenv()

# MySQL connection
mysql_url = URL.create(
    drivername="mysql+pymysql",
    username=os.getenv("MYSQL_USER"),
    password=os.getenv("MYSQL_PASSWORD"),
    host=os.getenv("MYSQL_HOST"),
    port=int(os.getenv("MYSQL_PORT", 3306)),
    database=os.getenv("MYSQL_DATABASE"),
)

mysql_engine = create_engine(
    mysql_url,
    pool_pre_ping=True
)

# MongoDB Atlas connection
mongo_client = MongoClient(
    os.getenv("MONGODB_URI"),
    serverSelectionTimeoutMS=5000
)

mongo_db = mongo_client[os.getenv("MONGODB_DATABASE")]


def check_mysql():
    with mysql_engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return True


def check_mongodb():
    mongo_client.admin.command("ping")
    return True
