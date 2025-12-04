# backend/blockchain/footchain_node.py
import os
import json
import time
import hashlib
import requests
from flask import Flask, jsonify, request
from backend.blockchain.block_utils import sha256_hex, merkle_root
from backend.blockchain.signature_utils import verify_signature, import_keys_hex, export_keys_hex, generate_keypair

# Basic config
app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

PORT = int(os.getenv("PORT", "5000"))
NODE_ID = os.getenv("NODE_ID", f"node_{PORT}")
PEERS = json.loads(os.getenv("PEERS", "[]"))

CHAIN_FILE = os.path.join(DATA_DIR, f"chain_{PORT}.json")
PEERS_FILE = os.path.join(DATA_DIR, f"peers_{PORT}.json")
VALIDATORS_FILE = os.path.join(DATA_DIR, "validators"".json")
KEYS_DIR = os.path.join(DATA_DIR, "keys")
# Node private key file (optional)
NODE_KEY_FILE = os.path.join(KEYS_DIR, f"{NODE_ID}_private.txt")

# Ensure data dir
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(KEYS_DIR, exist_ok=True)

# Load validators
if os.path.exists(VALIDATORS_FILE) and os.path.getsize(VALIDATORS_FILE) > 0:
    with open(VALIDATORS_FILE, "r") as f:
        VALIDATORS = json.load(f)
else:
    VALIDATORS = {}

# Create chain file if missing (genesis)
if not os.path.exists(CHAIN_FILE) or os.path.getsize(CHAIN_FILE) == 0:
    genesis = [{
        "index": 0,
        "timestamp": time.time(),
        "transactions": [],
        "prev_hash": "0"*64,
        "merkle_root": "0"*64,
        "hash": "0"*64,
        "proposer": None,
        "proposer_signature": None
    }]
    with open(CHAIN_FILE, "w") as f:
        json.dump(genesis, f, indent=4)

# Load peers
if os.path.exists(PEERS_FILE) and os.path.getsize(PEERS_FILE) > 0:
    with open(PEERS_FILE, "r") as f:
        PEERS = json.load(f)
else:
    PEERS = PEERS if isinstance(PEERS, list) else []

# Utility: load/save chain
def get_chain():
    with open(CHAIN_FILE, "r") as f:
        return json.load(f)

def save_chain(chain):
    with open(CHAIN_FILE, "w") as f:
        json.dump(chain, f, indent=4)

def get_last_hash():
    chain = get_chain()
    return chain[-1]["hash"]

# Block creation (proposer must sign block externally in PoA)
def create_block(transactions, proposer):
    tx_hashes = [sha256_hex(tx) for tx in transactions]
    root = merkle_root(tx_hashes)
    chain = get_chain()
    prev_hash = chain[-1]["hash"]
    block = {
        "index": len(chain),
        "timestamp": time.time(),
        "transactions": transactions,
        "prev_hash": prev_hash,
        "merkle_root": root,
        "proposer": proposer,
    }
    block["hash"] = sha256_hex(json.dumps(block, sort_keys=True))
    return block

# Verify block structural integrity + merkle root + prev_hash linking
def verify_block_structure(block, expected_prev_hash=None):
    # check prev_hash matches local last if provided
    if expected_prev_hash is not None and block.get("prev_hash") != expected_prev_hash:
        return False, "prev_hash mismatch"
    # verify merkle root
    tx_hashes = [sha256_hex(tx) for tx in block.get("transactions", [])]
    calc_root = merkle_root(tx_hashes)
    if calc_root != block.get("merkle_root"):
        return False, "merkle_root mismatch"
    # verify block hash
    local_hash = sha256_hex(json.dumps({
        "index": block["index"],
        "timestamp": block["timestamp"],
        "transactions": block["transactions"],
        "prev_hash": block["prev_hash"],
        "merkle_root": block["merkle_root"],
        "proposer": block["proposer"]
    }, sort_keys=True))
    if local_hash != block.get("hash"):
        return False, "block hash invalid"
    return True, "ok"

# PoA: verify proposer is a known validator and that proposer_signature verifies block hash
def verify_block_proposer(block):
    proposer = block.get("proposer")
    sig = block.get("proposer_signature")
    if not proposer or not sig:
        return False, "missing proposer or signature"
    # proposer must exist in VALIDATORS
    if proposer not in VALIDATORS:
        return False, "proposer not a validator"
    vk_hex = VALIDATORS[proposer]
    # verify signature of the block.hash
    message = {"block_hash": block.get("hash")}
    ok = verify_signature(vk_hex, message, sig)
    if not ok:
        return False, "invalid proposer signature"
    return True, "ok"

# API: register peer
@app.route("/register_node", methods=["POST"])
def register_node():
    data = request.get_json()
    node_url = data.get("node_url")
    if not node_url:
        return jsonify({"error": "missing node_url"}), 400
    if node_url not in PEERS:
        PEERS.append(node_url)
        with open(PEERS_FILE, "w") as f:
            json.dump(PEERS, f, indent=4)
    return jsonify({"status": "registered", "peers": PEERS})

# API: register and broadcast node (so all peers know)
@app.route("/register_and_broadcast_node", methods=["POST"])
def register_and_broadcast_node():
    data = request.get_json()
    node_url = data.get("node_url")
    # register locally
    if node_url and node_url not in PEERS:
        PEERS.append(node_url)
        with open(PEERS_FILE, "w") as f:
            json.dump(PEERS, f, indent=4)
    # broadcast
    for peer in list(PEERS):
        try:
            requests.post(f"{peer}/register_node", json={"node_url": node_url}, timeout=3)
        except:
            continue
    return jsonify({"status": "broadcast_complete", "peers": PEERS})

# API: receive a block broadcasted by a peer
@app.route("/receive_block", methods=["POST"])
def receive_block():
    data = request.get_json()
    block = data.get("block")
    if not block:
        return jsonify({"error": "missing block"}), 400
    # Check if block.index == local_last_index + 1or it's further ahead
    chain = get_chain()
    local_last_index = chain[-1]["index"]
    # If block index is exactly next
    if block["index"] == local_last_index + 1:
        ok, reason = verify_block_structure(block, expected_prev_hash=chain[-1]["hash"])
        if not ok:
            return jsonify({"error": "structure_fail", "reason": reason}), 400
        ok2, reason2 = verify_block_proposer(block)
        if not ok2:
            return jsonify({"error": "proposer_fail", "reason": reason2}), 400
        chain.append(block)
        save_chain(chain)
        return jsonify({"status": "appended", "index": block["index"]})
    # If block index is ahead (peer has longer chain), trigger conflict resolution
    if block["index"] > local_last_index + 1:
        # fetch peer chain and attempt to resolve
        resolve_conflicts()
        return jsonify({"status": "conflict_resolve_triggered"})
    return jsonify({"status": "ignored", "reason": "block not needed"})

# API: propose a block (by this node). Node must sign the block before broadcasting.
@app.route("/propose_block", methods=["POST"])
def propose_block():
    data = request.get_json()
    transactions = data.get("transactions", [])
    # create block locally (not yet signed)
    block = create_block(transactions, proposer=NODE_ID)
    # node should sign block.hash using its private key and attach proposer_signature
    # load node private key
    if not os.path.exists(NODE_KEY_FILE):
        # If no key exists, create one for convenience (dev only)
        sk, vk = generate_keypair()
        sk_hex, vk_hex = export_keys_hex(sk, vk)
        with open(NODE_KEY_FILE, "w") as f:
            f.write(sk_hex)
    with open(NODE_KEY_FILE, "r") as f:
        sk_hex = f.read().strip()
    # sign block.hash
    # sign_message expects key object; import_keys_hex helper can be used
    from backend.blockchain.signature_utils import import_keys_hex, sign_message
    # import private key only (we need dummy vk)
    sk_obj = import_keys_hex(sk_hex, vk_hex=list(VALIDATORS.values())[0])[0]
    # sign block hash message
    block_signature = sign_message(sk_obj, {"block_hash": block["hash"]})
    block["proposer_signature"] = block_signature
    # append locally if proposer is authorized (PoA)
    if NODE_ID not in VALIDATORS:
        return jsonify({"error": "node not authorized proposer"}), 403
    # append and broadcast
    chain = get_chain()
    chain.append(block)
    save_chain(chain)
    # broadcast to peers
    for peer in list(PEERS):
        try:
            requests.post(f"{peer}/receive_block", json={"block": block}, timeout=3)
        except:
            continue
    return jsonify({"status": "proposed_and_broadcast", "index": block["index"], "hash": block["hash"]})

# Resolve conflicts (longest valid chain)
@app.route("/resolve_conflicts", methods=["GET"])
def resolve_conflicts():
    chain = get_chain()
    max_length = len(chain)
    new_chain = None
    for peer in list(PEERS):
        try:
            res = requests.get(f"{peer}/chain", timeout=3)
            if res.status_code != 200:
                continue
            peer_chain = res.json()
            if len(peer_chain) > max_length and validate_chain(peer_chain):
                max_length = len(peer_chain)
                new_chain = peer_chain
        except:
            continue
    if new_chain:
        save_chain(new_chain)
        return jsonify({"status": "replaced", "new_length": max_length})
    return jsonify({"status": "kept", "length": len(chain)})

# Chain endpoint
@app.route("/chain", methods=["GET"])
def chain_view():
    return jsonify(get_chain())

# Verify product endpoint (search chain for product_uid)
@app.route("/verify/<product_uid>", methods=["GET"])
def verify_product(product_uid):
    chain = get_chain()
    for block in chain:
        for tx in block.get("transactions", []):
            if tx.get("product_uid") == product_uid:
                # optionally verify the product signature again here
                return jsonify({
                    "product_uid": tx.get("product_uid"),
                    "product_name": tx.get("product_name"),
                    "verified": True,
                    "block_index": block.get("index"),
                    "timestamp": block.get("timestamp"),
                    "block_hash": block.get("hash")
                })
    return jsonify({"verified": False, "error": "not found"}), 404

# Simple chain validator
def validate_chain(chain):
    # verify genesis present and link integrity
    for i in range(1, len(chain)):
        prev = chain[i-1]
        curr = chain[i]
        # prev hash link
        if curr.get("prev_hash") != prev.get("hash"):
            return False
        ok, reason = verify_block_structure(curr, expected_prev_hash=prev.get("hash"))
        if not ok:
            return False
        ok2, reason2 = verify_block_proposer(curr)
        if not ok2:
            return False
    return True

if __name__ == "__main__":
    # print startup info
    print("Starting FootChain node:", NODE_ID, "port:", PORT)
    print("Known peers:", PEERS)
    app.run(host="0.0.0.0", port=PORT, debug=True)
