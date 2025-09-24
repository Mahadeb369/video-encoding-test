import json, time, base64, rsa, boto3, os, functools

def _b64_cf(raw: bytes) -> str:
    b = base64.b64encode(raw).decode("ascii")
    return b.replace("+","-").replace("/","~").replace("=","_")

@functools.lru_cache(maxsize=1)
def _load_private_key():
    key_param = os.getenv("CF_PRIVATE_KEY_PARAM")
    if key_param and os.path.exists(key_param):
        # Load from local file
        with open(key_param, 'rb') as f:
            return rsa.PrivateKey.load_pkcs1(f.read())
    else:
        # Load from SSM
        ssm = boto3.client("ssm", region_name=os.getenv("AWS_REGION","ap-south-1"))
        resp = ssm.get_parameter(Name=key_param, WithDecryption=True)
        return rsa.PrivateKey.load_pkcs1(resp["Parameter"]["Value"].encode())

def make_cf_signed_cookies(resource: str, ttl: int, key_id: str):
    exp = int(time.time()) + ttl
    policy = {"Statement":[{"Resource": resource,
                            "Condition":{"DateLessThan":{"AWS:EpochTime":exp}}}]}
    policy_json = json.dumps(policy, separators=(",",":")).encode()
    pk = _load_private_key()
    sig = rsa.sign(policy_json, pk, "SHA-1")
    return {
        "CloudFront-Key-Pair-Id": key_id,
        "CloudFront-Policy": _b64_cf(policy_json),
        "CloudFront-Signature": _b64_cf(sig),
    }, exp