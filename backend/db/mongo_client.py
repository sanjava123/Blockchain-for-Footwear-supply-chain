from pymongo import MongoClient
import os

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = "FootChainDB"

client = MongoClient(MONGO_URI)
db = client[DB_NAME]

# Collections
users_collection = db["user_sessions"]
