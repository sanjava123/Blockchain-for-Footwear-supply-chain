#!/usr/bin/env python3

import json
import os
import sys

# Ensure root import path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend.blockchain.signature_utils import generate_keypair, export_keys_hex

# --------------------------------------------------------
# FIXED PATHS → EVERYTHING NOW IN qr_codes FOLDER
# --------------------------------------------------------
DATA_DIR = os.path.join("backend", "blockchain", "data")
QR_DIR = os.path.join(DATA_DIR, "qr_codes")

VALIDATORS_FILE = os.path.join(QR_DIR, "validators.json")
KEYS_DIR = os.path.join(QR_DIR, "keys")

# Create directories if missing
os.makedirs(QR_DIR, exist_ok=True)
os.makedirs(KEYS_DIR, exist_ok=True)

# Define validator entities
validators = [
    "adidas_factory",
    "retail_partner",
    "delivery_agent"
]

# --------------------------------------------------------
# DELETE OLD validators.json IF EXISTS
# --------------------------------------------------------
if os.path.exists(VALIDATORS_FILE):
    os.remove(VALIDATORS_FILE)
    print("🗑 Deleted old validators.json")

existing_validators = {}

# --------------------------------------------------------
# GENERATE KEY PAIRS
# --------------------------------------------------------
for v in validators:
    sk, vk = generate_keypair()
    sk_hex, vk_hex = export_keys_hex(sk, vk)

    # Save private key securely
    private_key_path = os.path.join(KEYS_DIR, f"{v}_private.txt")
    with open(private_key_path, "w") as f:
        f.write(sk_hex)

    # Add public key into validators.json
    existing_validators[v] = vk_hex

# --------------------------------------------------------
# WRITE NEW validators.json
# --------------------------------------------------------
with open(VALIDATORS_FILE, "w") as f:
    json.dump(existing_validators, f, indent=4)

print("✅ Validator key pairs generated and saved successfully!")
print(f"→ Public keys saved in: {VALIDATORS_FILE}")
print(f"→ Private keys saved in: {KEYS_DIR}")
