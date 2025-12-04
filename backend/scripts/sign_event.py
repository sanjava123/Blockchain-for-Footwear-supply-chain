#!/usr/bin/env python3

import os
import sys
import json
import pandas as pd
from datetime import datetime
from pymongo import MongoClient
from dotenv import load_dotenv

# ------------------------------------------------------
# FIX PYTHON PATH
# ------------------------------------------------------
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.blockchain.signature_utils import import_keys_hex, sign_message

# ------------------------------------------------------
# LOAD .env
# ------------------------------------------------------
load_dotenv()
MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("DB_NAME", "Footchain1")
COMPANY_NAME = (os.getenv("COMPANY_NAME") or "adidas").strip().lower()

if not MONGO_URI:
    raise ValueError("❌ Missing MONGO_URI in environment.")

client = MongoClient(MONGO_URI)
db = client[DB_NAME]

# COLLECTION FOR SIGNED PRODUCTS
collection = db[f"{COMPANY_NAME}_signed_units"]

# ------------------------------------------------------
# DIRECT PATHS
# ------------------------------------------------------
DATA_DIR = os.path.abspath(os.path.join(ROOT_DIR, "backend", "blockchain", "data"))
COMPANY_DIR = os.path.join(DATA_DIR, "companies", COMPANY_NAME)
os.makedirs(COMPANY_DIR, exist_ok=True)

EXCEL_FILE = os.getenv("EXCEL_FILE_PATH") or os.path.join(COMPANY_DIR, "uploaded_data.xlsx")
VALIDATORS_FILE = os.getenv("VALIDATORS_FILE") or os.path.join(DATA_DIR, "validators.json")
KEY_PREFIX = os.getenv("COMPANY_KEY_PREFIX") or f"{COMPANY_NAME}_factory"
PRIVATE_KEY_FILE = os.getenv("PRIVATE_KEY_FILE") or os.path.join(DATA_DIR, "keys", f"{KEY_PREFIX}_private.txt")
PUBLIC_KEY_FILE = os.getenv("PUBLIC_KEY_FILE") or os.path.join(DATA_DIR, "keys", f"{KEY_PREFIX}_public.txt")

OUTPUT_JSON = os.path.join(COMPANY_DIR, "signed_products.json")


# ------------------------------------------------------
# MAIN SIGNING FUNCTION
# ------------------------------------------------------
def sign_products():

    # Check files exist
    if not os.path.exists(EXCEL_FILE):       print("❌ Excel missing"); return
    if not os.path.exists(PRIVATE_KEY_FILE): print("❌ Private key missing"); return
    if not os.path.exists(PUBLIC_KEY_FILE):  print("❌ Public key missing"); return
    if not os.path.exists(VALIDATORS_FILE):  print("❌ validators.json missing"); return

    # Load validators
    with open(VALIDATORS_FILE, "r") as f:
        validators = json.load(f).get("validators", [])

    # Load keys as hex
    with open(PRIVATE_KEY_FILE, "r") as f:
        sk_hex = f.read().strip()

    with open(PUBLIC_KEY_FILE, "r") as f:
        vk_hex = f.read().strip()

    # Convert hex → keys
    sk, vk = import_keys_hex(sk_hex, vk_hex)

    # Load Excel
    print("\n📄 Reading Excel:", EXCEL_FILE)
    df = pd.read_excel(EXCEL_FILE)

    print("🔏 Generating unit-wise UIDs + signing + inserting to MongoDB...\n")

    signed_units = []
    total_units = 0

    # Clear old MongoDB records
    collection.delete_many({})

    for _, row in df.iterrows():

        product_id = str(row["Product_ID"])
        quantity = int(row["Quantity"])

        for unit in range(1, quantity + 1):

            unit_uid = f"{product_id}-U{unit}"

            # FULL DETAILS FOR BLOCKCHAIN + QR
            payload = {
                "product_uid": unit_uid,
                "unit_number": unit,
                "quantity_total": quantity,

                "product_id": product_id,
                "product_name": row["Product_Name"],
                "brand": row["Brand_Name"],
                "batch_number": str(row["Batch_Number"]),

                "category": row["Category"],
                "material_type": row["Material_Type"],
                "factory_location": row["Factory_Location"],
                "manufacture_date": str(row["Manufacture_Date"]),
                "retail_price": str(row["Retail_Price"]),

                "public_key": vk_hex,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }

            # Minimal signing message
            sign_data = {
                "product_uid": payload["product_uid"],
                "product_name": payload["product_name"],
                "batch_number": payload["batch_number"],
                "brand": payload["brand"]
            }

            sign_msg = json.dumps(sign_data, separators=(",", ":"))
            signature = sign_message(sk, sign_msg)
            payload["signature"] = signature

            signed_units.append(payload)

            # Insert into MongoDB
            collection.insert_one(payload)

            total_units += 1
            print(f"✔ Signed + Inserted → {unit_uid}")

    # Save to JSON
    if os.path.exists(OUTPUT_JSON):
        os.remove(OUTPUT_JSON)

    final_output = {
        "company": COMPANY_NAME,
        "validators": validators,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "total_units": total_units,
        "products": signed_units
    }

    with open(OUTPUT_JSON, "w") as f:
        json.dump(final_output, f, indent=4)

    print("\n COMPLETED")
    print(" JSON saved at:", OUTPUT_JSON)
    print(f" Inserted into MongoDB collection: {COMPANY_NAME}_signed_units")
    print(" Total units processed:", total_units)


# ------------------------------------------------------
# RUN SCRIPT
# ------------------------------------------------------
if __name__ == "__main__":
    sign_products()
