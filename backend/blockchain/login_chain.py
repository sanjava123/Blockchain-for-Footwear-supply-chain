"""
Lightweight identity chain for recording decentralized role logins.
Each entry is hashed and linked to the previous entry to maintain integrity.
"""

from __future__ import annotations
import sys
sys.stdout.reconfigure(encoding='utf-8')


import json
import os
import time
import hashlib
from typing import Dict, Any, List

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
CHAIN_FILE = os.path.join(DATA_DIR, "identity_chain.json")

os.makedirs(DATA_DIR, exist_ok=True)


def _hash_dict(payload: Dict[str, Any]) -> str:
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _ensure_chain() -> None:
    if os.path.exists(CHAIN_FILE) and os.path.getsize(CHAIN_FILE) > 0:
        return
    genesis = {
        "index": 0,
        "timestamp": time.time(),
        "prev_hash": "0" * 64,
        "data_hash": "0" * 64,
        "payload": {"message": "genesis"},
    }
    genesis["hash"] = _hash_dict(genesis)
    with open(CHAIN_FILE, "w", encoding="utf-8") as f:
        json.dump([genesis], f, indent=4)


def _load_chain() -> List[Dict[str, Any]]:
    _ensure_chain()
    with open(CHAIN_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_chain(chain: List[Dict[str, Any]]) -> None:
    with open(CHAIN_FILE, "w", encoding="utf-8") as f:
        json.dump(chain, f, indent=4)


def append_identity_record(details: Dict[str, Any]) -> Dict[str, Any]:
    """
    Append a login record to the identity chain.
    Expected details keys: role, company, name, email, location, meta
    """
    required = ("role", "company", "name", "email")
    if any(not details.get(key) for key in required):
        raise ValueError("Missing required identity fields.")

    chain = _load_chain()
    prev_hash = chain[-1]["hash"]
    timestamp = time.time()

    payload = {
        "role": details["role"],
        "company": details["company"],
        "name": details["name"],
        "email": details["email"],
        "location": details.get("location"),
        "meta": details.get("meta", {}),
        "timestamp": timestamp,
    }
    data_hash = _hash_dict(payload)

    entry = {
        "index": len(chain),
        "timestamp": timestamp,
        "prev_hash": prev_hash,
        "data_hash": data_hash,
        "payload": payload,
    }
    entry["hash"] = _hash_dict(entry)
    chain.append(entry)
    _save_chain(chain)
    return entry


__all__ = ["append_identity_record"]

