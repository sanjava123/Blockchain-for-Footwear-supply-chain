#!/usr/bin/env python3
"""
generate_qr_code.py (universal fixed version)
- Reads Excel manifest for ANY brand
- Normalizes columns
- Auto-creates product_uid if missing
- Auto-creates signature if missing
- Converts all data to JSON-safe types (fix for Timestamp + numpy)
- Generates QR PNG + encrypted PNG
- Stores QR documents in MongoDB
"""

import os
import io
import json
import pandas as pd
from datetime import datetime
import numpy as np

import qrcode
from pymongo import MongoClient
from bson.binary import Binary
from dotenv import load_dotenv
from cryptography.fernet import Fernet
import hashlib
import sys

# UTF-8 for Windows terminals
sys.stdout.reconfigure(encoding="utf-8")

# ------------------------------------------------
# Load environment
# ------------------------------------------------
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
FERNET_KEY = os.getenv("QR_ENCRYPTION_KEY")
COMPANY_SLUG = os.getenv("COMPANY_SLUG")
EXCEL_PATH = os.getenv("EXCEL_PATH")
SIGNED_JSON_PATH = os.getenv("SIGNED_JSON_PATH")
QR_OUTPUT_DIR = os.getenv("QR_OUTPUT_DIR")

if not all([MONGO_URI, FERNET_KEY, COMPANY_SLUG, EXCEL_PATH, SIGNED_JSON_PATH, QR_OUTPUT_DIR]):
    raise RuntimeError("Missing required environment variables.")

fernet = Fernet(FERNET_KEY)

# ------------------------------------------------
# MongoDB Setup
# ------------------------------------------------
client = MongoClient(MONGO_URI)
company_db = client[f"Footchain_{COMPANY_SLUG}"]
product_collection = company_db["qr_units"]
product_collection.delete_many({})

# ------------------------------------------------
# QR generator helper
# ------------------------------------------------
def make_qr(payload):
    qr = qrcode.QRCode(box_size=6, border=2)
    qr.add_data(json.dumps(payload, separators=(",", ":"), ensure_ascii=False))
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# ------------------------------------------------
# Convert ALL values to JSON-safe types
# ------------------------------------------------
def normalize_json_rows(rows):
    normalized = []
    for r in rows:
        clean = {}
        for k, v in r.items():

            # pandas Timestamp → ISO
            if hasattr(v, "isoformat"):
                clean[k] = v.isoformat()

            # numpy types → python ints
            elif isinstance(v, (np.integer, np.int64)):
                clean[k] = int(v)

            else:
                clean[k] = v

        normalized.append(clean)
    return normalized


# ------------------------------------------------
# Load + auto-fix Excel
# ------------------------------------------------
def load_manifest(path):
    df = pd.read_excel(path)

    # Normalize column names
    df.columns = [c.strip().lower() for c in df.columns]

    required = ["product_id", "product_name", "batch_number", "manufacture_date", "quantity"]
    for col in required:
        if col not in df.columns:
            raise ValueError(f"Excel missing required column: {col}")

    # ---------------------------
    # Auto-create product_uid
    # ---------------------------
    if "product_uid" not in df.columns:
        print("product_uid missing → generating...")
        uids = []
        for _, row in df.iterrows():
            base = f"{row['product_id']}_{row['batch_number']}_{row['manufacture_date']}"
            uid = hashlib.sha256(base.encode()).hexdigest()[:20]
            uids.append(uid)
        df["product_uid"] = uids

    # ---------------------------
    # Auto-create signature
    # ---------------------------
    if "signature" not in df.columns:
        print("signature missing → generating...")
        sigs = []
        for _, row in df.iterrows():
            base = f"{row['product_uid']}_{row['batch_number']}_{row['manufacture_date']}"
            sig = hashlib.sha256(base.encode()).hexdigest()[:32]
            sigs.append(sig)
        df["signature"] = sigs

    # Brand fallback
    if "brand" not in df.columns:
        df["brand"] = COMPANY_SLUG.upper()

    return df


# ------------------------------------------------
# Main generator
# ------------------------------------------------
def generate():

    print("Loading manifest:", EXCEL_PATH)

    df = load_manifest(EXCEL_PATH)

    print("Excel rows:", len(df))

    # Convert to list of dicts
    products = df.to_dict(orient="records")
    products = normalize_json_rows(products)

    # Save clean JSON file
    with open(SIGNED_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump({"products": products}, f, indent=4, ensure_ascii=False)

    print("Saved JSON:", SIGNED_JSON_PATH)

    total = 0

    # -----------------------------------------
    # Generate QR units
    # -----------------------------------------
    for p in products:
        parent_uid = p["product_uid"]
        qty = int(p["quantity"])

        print(f"Generating {qty} units for:", parent_uid)

        for i in range(1, qty + 1):

            unit_uid = f"{parent_uid}-{i:03d}"

            payload = {
                "unit_uid": unit_uid,
                "parent_uid": parent_uid,
                "model_name": p["product_name"],
                "brand": p["brand"],
                "batch_number": p["batch_number"],
                "signature": p["signature"],
                "timestamp": datetime.utcnow().isoformat()
            }

            # Make QR (un-encrypted PNG)
            qr_bytes = make_qr(payload)

            # Encrypted PNG bytes
            encrypted = fernet.encrypt(qr_bytes)

            # Save QR PNG locally
            file_path = os.path.join(QR_OUTPUT_DIR, f"{unit_uid}.png")
            with open(file_path, "wb") as img:
                img.write(qr_bytes)

            # Save to MongoDB
            product_collection.insert_one({
                "unit_uid": unit_uid,
                "parent_uid": parent_uid,
                "brand": p["brand"],
                "model_name": p["product_name"],
                "batch_number": p["batch_number"],
                "signature": p["signature"],
                "timestamp": datetime.utcnow(),
                "encrypted_png": Binary(encrypted),
                "raw_data": p
            })

            total += 1

    print("QR Generation Completed. Total Units:", total)


if __name__ == "__main__":
    generate()
