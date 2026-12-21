"""Reproduce the synthetic checks and verify the distributed files."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parent
PYTHON = [sys.executable, "-I", "-B", "-S", "-X", "utf8"]
if not __debug__:
    raise SystemExit("Run without -O")
manifest = json.loads((ROOT / "MANIFEST_SHA256.json").read_text("utf-8"))
for name, expected in manifest.items():
    data = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != expected:
        raise SystemExit("File changed: " + name)
print("MANIFEST MATCH", len(manifest), flush=True)
for args in ["policy_test.py", "cross_test.py", "econ_test.py", "validate_multi.py",
             "dynamic_test.py", "audit.py", "audit.py DYNAMIC.json", "audit.py EXAMPLE_REPLAY.json"]:
    subprocess.run(PYTHON + args.split(), cwd=ROOT, check=True)

client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
proc = subprocess.Popen(PYTHON + ["main.py", "--silent"], cwd=ROOT,
                        stdout=subprocess.PIPE, text=True)
try:
    url = proc.stdout.readline().strip()
    origin = url.rsplit("/", 1)[0]
    for page, query in zip(["policy", "cross", "economy", "multi", "binary"],
                           ["连续跨期", "跨期", "经济", "多维", "研究"]):
        with client.open(url + "?" + page, timeout=10) as response:
            assert b"<script>" in response.read()
        def post(**extra):
            payload = json.dumps(dict(q=query, **extra)).encode()
            req = urllib.request.Request(url, payload, {"Origin": origin})
            with client.open(req, timeout=15) as response:
                return json.load(response)
        sample = post()
        record = post(d=sample, prev="") if page == "binary" else post(
            data=sample[0], events=[], parent=-1, prev="")
        assert "error" not in record and ("sha256" in record or "hash" in record)
    try:
        client.open(urllib.request.Request(url, b"{}"), timeout=5)
    except urllib.error.HTTPError as err:
        assert err.code == 403
    else:
        raise AssertionError("missing Origin accepted")
finally:
    proc.terminate()
    proc.wait(timeout=5)
print("LOCAL HTTP MATCH 5 / ORIGIN CHECK OK")
