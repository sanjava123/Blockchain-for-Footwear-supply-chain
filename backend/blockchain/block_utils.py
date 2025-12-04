import hashlib
import json

# ------------------------------------------
# 🔹 SHA-256 Hashing Helper
# ------------------------------------------
def sha256_hex(data: str) -> str:
    """Return the SHA-256 hash (hex) of the given string."""
    if not isinstance(data, str):
        data = json.dumps(data, sort_keys=True)
    return hashlib.sha256(data.encode()).hexdigest()


# ------------------------------------------
# 🔹 Merkle Root Calculation
# ------------------------------------------
def merkle_root(hashes):
    """
    Given a list of transaction hashes, compute the Merkle root.
    """
    if not hashes:
        return "0" * 64
    layer = [h for h in hashes]
    while len(layer) > 1:
        # if odd number of items, duplicate last one
        if len(layer) % 2 == 1:
            layer.append(layer[-1])
        new_layer = []
        for i in range(0, len(layer), 2):
            combined = layer[i] + layer[i + 1]
            new_hash = sha256_hex(combined)
            new_layer.append(new_hash)
        layer = new_layer
    return layer[0]


# ------------------------------------------
# 🔹 Merkle Proof Generation
# ------------------------------------------
def merkle_proof(hashes, target_hash):
    """
    Return Merkle proof for a target hash within the list of hashes.
    Each proof entry: {hash: <sibling>, is_left: True/False}
    """
    if target_hash not in hashes:
        return None
    idx = hashes.index(target_hash)
    proof = []
    layer = list(hashes)
    while len(layer) > 1:
        if len(layer) % 2 == 1:
            layer.append(layer[-1])
        sibling_idx = idx ^ 1  # XOR to find sibling index
        proof.append({"hash": layer[sibling_idx], "is_left": sibling_idx < idx})
        idx //= 2
        new_layer = []
        for i in range(0, len(layer), 2):
            combined = layer[i] + layer[i + 1]
            new_layer.append(sha256_hex(combined))
        layer = new_layer
    return proof


# ------------------------------------------
# 🔹 Merkle Proof Verification
# ------------------------------------------
def verify_merkle_proof(target_hash, proof, merkle_root_value):
    """
    Verify that target_hash leads to the given Merkle root via proof.
    """
    computed = target_hash
    for p in proof:
        if p["is_left"]:
            computed = sha256_hex(p["hash"] + computed)
        else:
            computed = sha256_hex(computed + p["hash"])
    return computed == merkle_root_value
