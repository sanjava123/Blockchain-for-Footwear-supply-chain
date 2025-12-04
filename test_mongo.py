from pymongo import MongoClient
from pymongo.errors import PyMongoError

MONGO_URI = "mongodb://127.0.0.1:27017/"
DB_NAME = "FootChainDB"

try:
    print("Connecting to MongoDB...")
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)

    # Forces a server check
    server_info = client.server_info()
    print("\n[✓] MongoDB Connected Successfully!")
    print("Server Info:", server_info)

    db = client[DB_NAME]
    test_col = db["connection_test"]

    # Insert test document
    test_doc = {"status": "ok", "message": "MongoDB connection works!", "id": 1}

    result = test_col.insert_one(test_doc)

    print("\n[✓] Test Document Inserted!")
    print("Inserted ID:", result.inserted_id)

    # Fetch the document back
    fetched = test_col.find_one({"id": 1})
    print("\n[✓] Retrieved From DB:", fetched)

except PyMongoError as e:
    print("\n[✗] MongoDB Error:", e)
except Exception as e:
    print("\n[✗] General Error:", e)
