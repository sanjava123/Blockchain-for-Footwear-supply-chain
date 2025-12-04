import json
from ecdsa import SigningKey, VerifyingKey, SECP256k1, BadSignatureError

# Generate new keypair
def generate_keypair():
    sk = SigningKey.generate(curve=SECP256k1)
    vk = sk.get_verifying_key()
    return sk, vk

# Export keys as hex
def export_keys_hex(sk, vk):
    return sk.to_string().hex(), vk.to_string().hex()

# Import keys from hex
def import_keys_hex(sk_hex, vk_hex):
    sk = SigningKey.from_string(bytes.fromhex(sk_hex), curve=SECP256k1)
    vk = VerifyingKey.from_string(bytes.fromhex(vk_hex), curve=SECP256k1)
    return sk, vk

# Sign message
def sign_message(sk, message_dict):
    msg = json.dumps(message_dict, sort_keys=True).encode()
    return sk.sign(msg).hex()

# Verify signature
def verify_signature(vk_hex, message_dict, sig_hex):
    try:
        vk = VerifyingKey.from_string(bytes.fromhex(vk_hex), curve=SECP256k1)
        msg = json.dumps(message_dict, sort_keys=True).encode()
        vk.verify(bytes.fromhex(sig_hex), msg)
        return True
    except BadSignatureError:
        return False
