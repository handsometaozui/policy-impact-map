"""
smoke.py — PolicyGraph pre-demo smoke test (cross-platform)
Usage:
    python smoke.py                          # default: localhost:8000 / 5173
    python smoke.py http://localhost:8000    # custom backend
    python smoke.py http://localhost:8000 http://localhost:5173
"""
import sys
import urllib.request
import urllib.error
import json

BACKEND  = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
FRONTEND = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:5173"

POLICY_IDS = [
    "policy_2023_nev_tax",
    "policy_2024_battery_std",
    "policy_2021_unified_market",
    "policy_2022_lithium_supply",
]

passed = 0
failed = 0

def check(label: str, url: str, expect: int = 200, method: str = "GET", body: bytes | None = None):
    global passed, failed
    try:
        req = urllib.request.Request(url, data=body, method=method)
        if body:
            req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=10) as r:
            status = r.status
    except urllib.error.HTTPError as e:
        status = e.code
    except Exception as e:
        status = 0
        print(f"  \033[31m✗\033[0m  {label}  (error: {e})")
        failed += 1
        return

    if status == expect:
        print(f"  \033[32m✓\033[0m  {label}  ({status})")
        passed += 1
    else:
        print(f"  \033[31m✗\033[0m  {label}  (expected {expect}, got {status})  → {url}")
        failed += 1

print("\n1. Backend health")
check("GET /api/health", f"{BACKEND}/api/health")

print("\n2. Prebuilt policies list")
check("GET /api/policies", f"{BACKEND}/api/policies")

print("\n3. Seeded policy cache (all 4 must return 200)")
for pid in POLICY_IDS:
    check(f"GET /api/policies/{pid}", f"{BACKEND}/api/policies/{pid}")

print("\n4. Analyze endpoint (400 on short text = route exists)")
check("POST /api/analyze (short text → 400)",
      f"{BACKEND}/api/analyze", expect=400, method="POST",
      body=json.dumps({"text": "too short"}).encode())

print("\n5. Export endpoint")
check("POST /api/export/policy_2023_nev_tax/docx",
      f"{BACKEND}/api/export/policy_2023_nev_tax/docx", expect=200, method="POST",
      body=b"{}")

print("\n6. Frontend")
check("GET / (HTML)", FRONTEND)

total = passed + failed
print("\n" + "─" * 40)
print(f"  Passed: \033[32m{passed}\033[0m / {total}")
if failed:
    print(f"  Failed: \033[31m{failed}\033[0m / {total}")
    print("\n  Fix failures before demo!")
    sys.exit(1)
else:
    print(f"  \033[32mAll checks passed — ready for demo!\033[0m")
