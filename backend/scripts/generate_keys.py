#!/usr/bin/env python3

from ecdsa import SigningKey, SECP256k1
import os

# -----------------------
# CONFIG
# -----------------------
COMPANY_NAME = "adidas"   # change later for nike, puma, etc.

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(BASE_DIR, "blockchain", "data")
KEY_DIR = os.path.join(DATA_DIR, "keys")

os.makedirs(KEY_DIR, exist_ok=True)

PRIVATE_KEY_FILE = os.path.join(KEY_DIR, f"{COMPANY_NAME}_factory_private.txt")
PUBLIC_KEY_FILE  = os.path.join(KEY_DIR, f"{COMPANY_NAME}_factory_public.txt")

# -----------------------
# GENERATE KEYS
# -----------------------
print("🔐 Generating ECDSA keys...")

sk = SigningKey.generate(curve=SECP256k1)
vk = sk.get_verifying_key()

# Convert to hex strings
sk_hex = sk.to_string().hex()
vk_hex = vk.to_string().hex()

# Save keys to files (HEX ONLY)
with open(PRIVATE_KEY_FILE, "w") as f:
    f.write(sk_hex)

with open(PUBLIC_KEY_FILE, "w") as f:
    f.write(vk_hex)

# -----------------------
# OUTPUT
# -----------------------
print("\n✅ KEYS GENERATED SUCCESSFULLY!")
print("Private key saved at:")
print("   ", PRIVATE_KEY_FILE)
print("\nPublic key saved at:")
print("   ", PUBLIC_KEY_FILE)

print("\n🔑 PUBLIC KEY TO ADD IN validators.json:")
print("{")
print(f'    "{COMPANY_NAME}_factory": "{vk_hex}"')
print("}")
