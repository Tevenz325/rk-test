import re
import time
import random
import requests
import ddddocr

B = "https://rajakomen.com"
REG = B + "/advertiser/daftar.php"
CAP = B + "/captcha.php"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

SRV_RE = re.compile(r'<div class="field_form"([^>]*)>(.*?)</div>', re.S)
NAMES = ["Andi Pratama", "Siti Rahayu", "Budi Santoso", "Dewi Kartika", "Rizky Hidayat",
         "Maya Sari", "Agus Salim", "Fitri Handayani", "Joko Saputra", "Rina Susanti"]

TARGET = 3
ocr = ddddocr.DdddOcr(show_ad=False)
s = requests.Session()
s.headers.update({"User-Agent": UA})


def visible(html):
    out = []
    for m in SRV_RE.finditer(html):
        txt = re.sub(r"<[^>]+>", " ", m.group(2))
        txt = re.sub(r"\s+", " ", txt).strip()
        if txt:
            out.append(txt[:170])
    return out


def get_ip():
    try:
        return requests.get("https://api.ipify.org", timeout=10).text.strip()
    except Exception as e:
        return "UNKNOWN " + str(e)[:60]


def one(i):
    r = s.get(REG, timeout=30)
    html = r.text
    vis = visible(html)
    if any("Terlalu banyak" in x for x in vis):
        return "RATELIMIT", vis, ""

    m = re.search(r'csrf_token"\s+value="([0-9a-f]+)"', html)
    if not m:
        print("  CSRF NOT FOUND. HEAD:", html[:300], flush=True)
        return "NO_CSRF", vis, ""

    cap = s.get(CAP, timeout=30)
    if cap.status_code != 200 or len(cap.content) < 500:
        print("  CAPTCHA BAD:", cap.status_code, len(cap.content), flush=True)
        return "CAPTCHA_BAD", [], ""

    code = ocr.classification(cap.content).strip()

    n = str(random.randint(10**9, 10**10 - 1))
    data = {
        "csrf_token": m.group(1),
        "txtnama": NAMES[(i - 1) % len(NAMES)] + str(i),
        "txttelp": "08" + n,
        "txtemail": "gh%d%d@mail.com" % (i, random.randint(10**7, 10**8)),
        "txtpwd": "Rahasia@123",
        "txtpwd_b": "Rahasia@123",
        "website": "",
        "tcode": code,
        "kirim": "Daftar Sekarang",
        "todo": "send_daftar",
    }

    resp = s.post(
        REG,
        data=data,
        headers={"Origin": B, "Referer": REG},
        timeout=40,
        allow_redirects=False,
    )
    loc = resp.headers.get("location", "")

    if "terima-kasih" in loc and "daftar_baru_adv" in loc:
        return "SUCCESS", [], loc
    if "kendala_teknis" in loc:
        return "TECHNICAL", [], loc

    msg = visible(resp.text)
    if any("Kode keamanan" in x for x in msg):
        return "CAPTCHA_FAIL", msg, loc
    if msg:
        return "REJECTED", msg, loc
    return "UNKNOWN", msg, loc


print("IP RUNNER:", get_ip(), flush=True)

succ = 0
tries = 0
capfail = 0
while succ < TARGET and tries < 20:
    tries += 1
    st, msg, loc = one(tries)

    if st == "SUCCESS":
        succ += 1
        print("[try %d] SUCCESS %d/%d" % (tries, succ, TARGET), flush=True)
    elif st == "RATELIMIT":
        print("[try %d] RATELIMIT - berhenti. akun=%d" % (tries, succ), flush=True)
        break
    elif st == "CAPTCHA_FAIL":
        capfail += 1
        print("[try %d] CAPTCHA_FAIL (retry)" % tries, flush=True)
    elif st in ("TECHNICAL", "UNKNOWN", "REJECTED"):
        print("[try %d] %s : %s" % (tries, st, msg[:1] if msg else ""), flush=True)
    else:
        print("[try %d] %s" % (tries, st), flush=True)

    time.sleep(3)

print("TOTAL_SUCCES=", succ, flush=True)
print("TOTAL_TRIES=", tries, flush=True)
print("CAPTCHA_FAIL=", capfail, flush=True)
