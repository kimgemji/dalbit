"""E-gen 달빛어린이병원 목록·상세(진료시간, 진료과목, 좌표) 수집."""
import json, re, html, ssl, urllib.request, urllib.parse, concurrent.futures as cf

SIDO_CODES = ["11","12","13","14","15","16","17","18","21","22","23","24","25","26","27","28","29"]
UA = {"User-Agent": "Mozilla/5.0 (dalbit-finder; +https://kimgemji.github.io/dalbit/)"}
_ctx = ssl.create_default_context(); _ctx.check_hostname = False; _ctx.verify_mode = ssl.CERT_NONE

def _get(url, data=None, timeout=30):
    req = urllib.request.Request(url, data=data, headers=UA)
    return urllib.request.urlopen(req, context=_ctx, timeout=timeout).read().decode("utf-8", "ignore")

def fetch_list():
    rows = []
    for code in SIDO_CODES:
        txt = _get("https://www.e-gen.or.kr/moonlight/sidoMlEmogList.do",
                   urllib.parse.urlencode({"loca": code}).encode())
        for r in json.loads(txt):
            r["SIDO"] = code
            rows.append(r)
    return rows

def _clean(s):
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()

def parse_detail(t):
    d = {}
    m = re.search(r'class="sub-innerBox hos_ontime".*?<ul[^>]*>(.*?)</ul>', t, re.S)
    hours = []
    if m:
        for li in re.findall(r"<li>(.*?)</li>", m.group(1), re.S):
            day = re.search(r"<span>\s*(\S+?)\s*:\s*</span>", li)
            if not day: continue
            rest = _clean(li.replace(day.group(0), ""))
            weeks = None
            wm = re.match(r"([\d,\s]+)째주\s*(.*)", rest)
            if wm:
                weeks = [int(x) for x in re.findall(r"\d", wm.group(1))]
                rest = wm.group(2).strip()
            hours.append({"day": day.group(1), "time": rest, "weeks": weeks})
    d["HOURS"] = hours
    m = re.search(r"<h3[^>]*>진료과목</h3>.*?<ul[^>]*>(.*?)</ul>", t, re.S)
    d["DEPTS"] = [_clean(x) for x in re.findall(r"<span>(.*?)</span>", m.group(1), re.S)] if m else []
    la = re.search(r'name="hiddenLatitude" value="([\d.]*)"', t)
    lo = re.search(r'name="hiddenLongitude" value="([\d.]*)"', t)
    d["LAT"] = float(la.group(1)) if la and la.group(1) else None
    d["LON"] = float(lo.group(1)) if lo and lo.group(1) else None
    m = re.search(r'class="hos_cat">기관구분</dt>\s*<dd>(.*?)</dd>', t, re.S)
    d["CAT"] = _clean(m.group(1)) if m else ""
    return d

def fetch_detail(code):
    q = urllib.parse.urlencode({"jsonSearchCondition": json.dumps({"emogcode": code}, separators=(",", ":"))})
    t = _get("https://www.e-gen.or.kr/moonlight/retrieve_moonlight_info.do?" + q)
    return parse_detail(t)

def enrich(rows, cache=None, delay=1.5):
    """상세정보를 순차로(서버 부담 최소화) 받는다. 실패하면 cache(이전 data.json)의 값을 유지."""
    import time
    cache = cache or {}
    ok = 0
    for r in rows:
        d = None
        for attempt in range(3):
            try:
                d = fetch_detail(r["EMOGCODE"]); break
            except Exception:
                time.sleep(30 * (attempt + 1))
        time.sleep(delay)
        if d and d["HOURS"]:
            r.update(d); r["DETAIL_OK"] = True; ok += 1
        elif r["EMOGCODE"] in cache:
            old = cache[r["EMOGCODE"]]
            for k in ("HOURS", "DEPTS", "LAT", "LON", "CAT"):
                if k in old: r[k] = old[k]
            r["DETAIL_OK"] = False
    return ok
