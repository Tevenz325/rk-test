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
NAMES = ["Andi Pratama", "Siti Rahayu", "Budi Santoso", "Dewi Kartika", "Rizky Hidayat"]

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


def attempt(i):
    print("IP RUNNER:", get_ip(), flush=True)

    r = s.get(REG, timeout=30)
    print("GET_STATUS:", r.status_code, "GET_LEN:", len(r.text), flush=True)
    html = r.text
    vis = visible(html)
    if any("Terlalu banyak" in x for x in vis):
        return "RATELIMIT", vis, ""

    m = re.search(r'csrf_token"\s+value="([0-9a-f]+)"', html)
    if not m:
        print("CSRF NOT FOUND. HEAD:", html[:400], flush=True)
        return "NO_CSRF", vis, ""

    cap = s.get(CAP, timeout=30)
    print("CAPTCHA HTTP:", cap.status_code, "bytes:", len(cap.content), flush=True)
    if cap.status_code != 200 or len(cap.content) < 500:
        return "CAPTCHA_BAD", [], ""

    code = ocr.classification(cap.content).strip()
    print("captcha solve:", code, flush=True)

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
    print("POST:", resp.status_code, loc, flush=True)

    if "terima-kasih" in loc and "daftar_baru_adv" in loc:
        return "SUCCESS", [], loc
    if "kendala_teknis" in loc:
        return "TECHNICAL", [], loc

    msg = visible(resp.text)
    if any("Kode keamanan" in x for x in msg):
        return "CAPTCHA_FAIL", msg, loc
    return "UNKNOWN", msg, loc


succ = 0
for i in range(1, 4):
    st, msg, loc = attempt(i)
    print("attempt %d: %s" % (i, st), flush=True)
    for x in msg[:3]:
        print("  msg:", x, flush=True)
    if st == "SUCCESS":
        succ += 1
    elif st == "RATELIMIT":
        print("rate limit terdeteksi", flush=True)
        break
    time.sleep(4)

print("TOTAL_SUCCES=", succ, flush=True)
