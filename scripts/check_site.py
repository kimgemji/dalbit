"""배포된 사이트 점검: sitemap의 모든 URL 200 여부, 홈 핵심 요소, 데이터 신선도."""
import json, sys, datetime, re, urllib.request, concurrent.futures as cf
BASE = "https://kimgemji.github.io/dalbit/"
MAX_AGE_DAYS = 9
errors = []

def get(u, tries=3):
    import time
    for i in range(tries):
        s, b = _get(u)
        if s == 200 or (s and s < 500): return s, b
        time.sleep(10)
    return s, b

def _get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "site-check"}), timeout=30)
        return r.status, r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, repr(e)

st, sm = get(BASE + "sitemap.xml")
urls = re.findall(r"<loc>(.*?)</loc>", sm) if st == 200 else []
if len(urls) < 100: errors.append(f"sitemap URL 수 이상: {len(urls)} (status {st})")
for extra in ["search.json", "app.js", "style.css", "robots.txt", "privacy.html"]:
    urls.append(BASE + extra)
with cf.ThreadPoolExecutor(16) as ex:
    for u, (s, _) in zip(urls, ex.map(get, urls)):
        if s != 200: errors.append(f"{s} {u}")

st, home = get(BASE)
for need in ['id="q"', 'id="near"', "app.js", "google-site-verification"]:
    if need not in home: errors.append(f"홈에 '{need}' 없음")
st, sj = get(BASE + "search.json")
try:
    d = json.loads(sj); nh = sum(1 for x in d if x.get("h"))
    if len(d) < 100: errors.append(f"search.json 병원 수 이상: {len(d)}")
    if nh < len(d) * 0.8: errors.append(f"진료시간 보유 비율 낮음: {nh}/{len(d)}")
except Exception as e:
    errors.append(f"search.json 파싱 실패 {e!r}")

upd = json.load(open("data_meta.json"))["updated"]
age = (datetime.date.today() - datetime.date.fromisoformat(upd)).days
if age > MAX_AGE_DAYS: errors.append(f"데이터가 {age}일 묵음 (기준일 {upd})")

print(f"checked {len(urls)} urls, data age {age}d")
if errors:
    print("\n".join(errors)); sys.exit(1)
print("OK")
