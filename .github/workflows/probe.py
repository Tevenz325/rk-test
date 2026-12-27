import re
import requests

B = "https://rajakomen.com"
REG = B + "/advertiser/daftar.php"
CAP = B + "/captcha.php"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

s = requests.Session()
s.headers.update({"User-Agent": UA})

print("=== GET FORM ===")
try:
    r = s.get(REG, timeout=30)
    print("GET_STATUS:", r.status_code)
    print("GET_LEN:", len(r.text))
    m = re.search(r'csrf_token"\s+value="([0-9a-f]+)"', r.text)
    print("CSRF_FOUND:", bool(m))
    for k in ["Terlalu banyak", "form1", "csrf_token", "captcha.php"]:
        print("MARKER", k, ":", k in r.text)
except Exception as e:
    print("GET_ERR:", repr(e)[:200])

print("=== GET CAPTCHA ===")
try:
    c = s.get(CAP, timeout=30)
    print("CAP_STATUS:", c.status_code)
    print("CAP_LEN:", len(c.content))
    print("CAP_MAGIC:", c.content[:8])
except Exception as e:
    print("CAP_ERR:", repr(e)[:200])

print("PROBE_DONE")
