#!/usr/bin/env python3
"""달빛어린이병원 정적 사이트 생성기.
중앙응급의료센터(E-gen) 공개 목록을 받아 docs/ 에 HTML을 만든다."""
import json, os, re, sys, html, datetime, urllib.parse, shutil

BASE_URL = os.environ.get("SITE_URL", "https://kimgemji.github.io/dalbit").rstrip("/")
SITE = "달빛어린이병원 찾기"
OUT = "docs"
SIDO = {"11":"서울특별시","12":"부산광역시","13":"대구광역시","14":"인천광역시","15":"광주광역시",
        "16":"대전광역시","17":"울산광역시","18":"세종특별자치시","21":"경기도","22":"강원특별자치도",
        "23":"충청북도","24":"충청남도","25":"전북특별자치도","26":"전라남도","27":"경상북도",
        "28":"경상남도","29":"제주특별자치도"}
SLUG = {"11":"seoul","12":"busan","13":"daegu","14":"incheon","15":"gwangju","16":"daejeon","17":"ulsan",
        "18":"sejong","21":"gyeonggi","22":"gangwon","23":"chungbuk","24":"chungnam","25":"jeonbuk",
        "26":"jeonnam","27":"gyeongbuk","28":"gyeongnam","29":"jeju"}
SHORT = {"11":"서울","12":"부산","13":"대구","14":"인천","15":"광주","16":"대전","17":"울산","18":"세종",
         "21":"경기","22":"강원","23":"충북","24":"충남","25":"전북","26":"전남","27":"경북","28":"경남","29":"제주"}

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
import egen

def load_rows(offline=False):
    """E-gen에서 새로 받는다. 실패하면(예: 해외 IP 차단) 저장된 data.json으로 빌드."""
    cache = {}
    if os.path.exists("data.json"):
        cache = {r["EMOGCODE"]: r for r in json.load(open("data.json", encoding="utf-8"))}
    if not offline:
        try:
            rows = egen.fetch_list()
            if len(rows) < 50: raise RuntimeError("목록이 너무 적음")
            if os.environ.get("SKIP_DETAIL") == "1":
                for r in rows:
                    old = cache.get(r["EMOGCODE"], {})
                    for k in ("HOURS","DEPTS","LAT","LON","CAT","DETAIL_OK"):
                        if k in old: r[k] = old[k]
            else:
                print("상세 갱신", egen.enrich(rows, cache), "곳")
            json.dump(rows, open("data.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            json.dump({"updated": datetime.date.today().isoformat()}, open("data_meta.json", "w"))
            return rows, True
        except Exception as e:
            print("E-gen 수집 실패, 저장된 data.json 사용:", repr(e))
    if not cache: raise SystemExit("data.json 없음")
    return list(cache.values()), False

def sigungu(addr, sido_code):
    parts = addr.split()
    if sido_code == "18" or len(parts) < 2:
        return "세종시" if sido_code == "18" else parts[0]
    sg = parts[1]
    # 수원시 장안구처럼 시+구 묶기
    if sg.endswith("시") and len(parts) > 2 and parts[2].endswith("구"):
        sg = sg + " " + parts[2]
    return sg

def esc(s): return html.escape(str(s or ""), quote=True)

def slugify(s):
    return re.sub(r"\s+", "-", s.strip())

def page(title, desc, path, body, crumbs=None, jsonld=None):
    url = f"{BASE_URL}/{urllib.parse.quote(path)}".rstrip("/") + ("/" if not path.endswith(".html") else "")
    crumb_html = ""
    if crumbs:
        crumb_html = '<nav class="crumb">' + " › ".join(
            f'<a href="{esc(u)}">{esc(t)}</a>' if u else esc(t) for t, u in crumbs) + "</nav>"
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    bc = ""
    if crumbs:
        items = [{"@type": "ListItem", "position": n, "name": t, "item": urllib.parse.urljoin(url, u) if u is not None else url}
                 for n, (t, u) in enumerate(crumbs, 1)]
        bc = '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}, ensure_ascii=False) + "</script>"
    depth = path.count("/")
    root = "../" * depth if depth else "./"
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="google-site-verification" content="bl_mXG3A8uHUiEOoLYOzm1Vi39jvPCLZHe239-JB5Bg" />
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="{esc(url)}">
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml"><meta name="theme-color" content="#0f1530">
<link rel="stylesheet" href="{root}style.css">{ld}{bc}
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6432452456853918" crossorigin="anonymous"></script>
</head><body><header><a class="logo" href="{root}">🌙 {SITE}</a></header><main>
{crumb_html}{body}
<p class="warn">⚠️ 진료시간·운영 여부는 병원 사정으로 자주 바뀝니다. 방문 전 꼭 전화로 확인하세요. 응급 상황(경련, 의식저하, 호흡곤란 등)은 바로 119.</p>
</main><footer>자료: 중앙응급의료센터(E-gen) 달빛어린이병원 목록 · 기준일 {TODAY} · <a href="{root}about.html">사이트 소개</a> · <a href="{root}privacy.html">개인정보처리방침</a></footer><script src="{root}app.js" defer></script></body></html>"""

def hosp_card(r, root):
    kind = "달빛어린이병원" if r["EMOGBABY"] == "04" else "취약지 소아 야간·휴일 진료기관"
    stop = ' <span class="stop">임시중단</span>' if r.get("STOPYN") == "Y" else ""
    hrs = esc(json.dumps(r.get("HOURS") or [], ensure_ascii=False, separators=(",", ":")))
    return f"""<li class="card" data-hours="{hrs}"><a class="name" href="{root}h/{r['EMOGCODE']}.html">{esc(r['NAME'])}</a>{stop} <span class="st"></span>
<div class="meta">{kind}</div><div>{esc(r['ADDR'])}</div><div class="today"></div>
<a class="tel" href="tel:{esc(r['TEL'])}">📞 {esc(r['TEL'])}</a></li>"""

def write(path, content):
    full = os.path.join(OUT, path)
    if full.endswith("/"): full += "index.html"
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(content)

DOW = {"월요일": "Monday", "화요일": "Tuesday", "수요일": "Wednesday", "목요일": "Thursday",
       "금요일": "Friday", "토요일": "Saturday", "일요일": "Sunday"}
TIME_RE = re.compile(r"(\d{1,2}):(\d{2})\s*~\s*(\d{1,2}):(\d{2})")

def hours_rows(r):
    """진료시간 표 HTML. E-gen에 실린 값만 그대로 보여준다."""
    h = r.get("HOURS") or []
    if not h:
        return '<tr><td colspan="2">진료시간 정보가 아직 수집되지 않았습니다. 병원에 전화로 확인하세요.</td></tr>'
    out = []
    for x in h:
        wk = ""
        if x.get("weeks") and len(x["weeks"]) < 5:
            wk = f' <small>({", ".join(map(str, x["weeks"]))}째 주만)</small>'
        out.append(f'<tr data-day="{esc(x["day"])}"><th>{esc(x["day"][:1] if x["day"] != "공휴일" else "공휴일")}</th><td>{esc(x["time"] if TIME_RE.search(x.get("time") or "") else "등록된 진료시간 없음")}{wk}</td></tr>')
    return "".join(out)

def opening_spec(r):
    spec = []
    for x in r.get("HOURS") or []:
        m = TIME_RE.search(x.get("time") or "")
        if not m or x["day"] not in DOW: continue
        if x.get("weeks") and len(x["weeks"]) < 5: continue
        o = f"{int(m.group(1)):02d}:{m.group(2)}"; c = f"{int(m.group(3)):02d}:{m.group(4)}"
        if c == "24:00": c = "23:59"
        spec.append({"@type": "OpeningHoursSpecification", "dayOfWeek": "https://schema.org/" + DOW[x["day"]], "opens": o, "closes": c})
    return spec

def summary_line(r):
    """'평일 18:00~24:00 · 토 09:00~18:00' 같은 요약 (실제 값 기반)."""
    h = {x["day"]: x["time"] for x in (r.get("HOURS") or []) if TIME_RE.search(x.get("time") or "")}
    if not h: return ""
    wd = [h.get(d) for d in ["월요일","화요일","수요일","목요일","금요일"]]
    parts = []
    if all(wd) and len(set(wd)) == 1: parts.append(f"평일 {wd[0]}")
    else:
        for d in ["월요일","화요일","수요일","목요일","금요일"]:
            if h.get(d): parts.append(f"{d[0]} {h[d]}")
    for d, lab in [("토요일","토"),("일요일","일"),("공휴일","공휴일")]:
        if h.get(d): parts.append(f"{lab} {h[d]}")
    return " · ".join(parts)

def main():
    global TODAY
    TODAY = datetime.date.today().isoformat()
    offline = "--offline" in sys.argv
    rows, fresh = load_rows(offline)
    if os.path.exists("data_meta.json"):
        TODAY = json.load(open("data_meta.json"))["updated"]  # 기준일 = 실제 데이터 수집일
    print("데이터:", "E-gen 새로 수집" if fresh else "저장본(data.json) 사용")
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    for f in ("style.css", "app.js", "favicon.svg"):
        shutil.copy(f, OUT)
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    urls = []

    by_sido = {}
    for r in rows:
        r["SGG"] = sigungu(r["ADDR"], r["SIDO"])
        by_sido.setdefault(r["SIDO"], {}).setdefault(r["SGG"], []).append(r)

    # 병원 상세
    for r in rows:
        sc = r["SIDO"]; sgg = r["SGG"]
        kind = "달빛어린이병원" if r["EMOGBABY"] == "04" else "취약지 소아 야간·휴일 진료기관"
        q = urllib.parse.quote(r["NAME"] + " " + r["ADDR"].split(",")[0])
        others = [o for o in by_sido[sc][sgg] if o is not r]
        other_html = ("<h2>같은 지역 다른 병원</h2><ul class='list'>" + "".join(hosp_card(o, "../") for o in others) + "</ul>") if others else ""
        summ = summary_line(r)
        lead = f"{esc(SIDO[sc])} {esc(sgg)}에 있는 {kind}입니다." + (f" E-gen에 등록된 진료시간은 {esc(summ)}입니다." if summ else "")
        depts = r.get("DEPTS") or []
        dept_html = f"<tr><th>진료과</th><td>{esc(', '.join(depts))}</td></tr>" if depts else ""
        hrs_json = esc(json.dumps(r.get("HOURS") or [], ensure_ascii=False, separators=(",", ":")))
        mapq = f"https://map.kakao.com/link/map/{urllib.parse.quote(r['NAME'])},{r['LAT']},{r['LON']}" if r.get("LAT") else f"https://map.kakao.com/?q={q}"
        egen = "https://www.e-gen.or.kr/moonlight/retrieve_moonlight_info.do?" + urllib.parse.urlencode({"jsonSearchCondition": json.dumps({"emogcode": r["EMOGCODE"]}, separators=(",", ":"))})
        stop = '<p class="stopmsg">⚠️ E-gen 목록에 <b>임시 운영중단</b>으로 표시된 기관입니다.</p>' if r.get("STOPYN") == "Y" else ""
        body = f"""<h1>{esc(r['NAME'])}</h1>{stop}
<p class="lead">{lead}</p>
<div class="status" data-hours="{hrs_json}"></div>
<table class="info"><tr><th>구분</th><td>{kind}</td></tr><tr><th>주소</th><td>{esc(r['ADDR'])}</td></tr>
<tr><th>전화</th><td><a href="tel:{esc(r['TEL'])}">{esc(r['TEL'])}</a></td></tr>{dept_html}</table>
<h2>진료시간</h2><table class="hours">{hours_rows(r)}</table>
<p class="small">법정공휴일에는 '공휴일' 시간이 적용됩니다. 출처: 중앙응급의료센터 E-gen ({TODAY} 기준)</p>
<p class="btns"><a class="btn" href="tel:{esc(r['TEL'])}">📞 전화하기</a><a class="btn" href="{esc(mapq)}" rel="nofollow">카카오맵</a>
<a class="btn" href="https://map.naver.com/p/search/{q}" rel="nofollow">네이버지도</a>
<a class="btn ghost" href="{esc(egen)}" rel="nofollow">E-gen 원문</a></p>
<h2>방문 전 확인하세요</h2>
<ul class="tips"><li>달빛어린이병원은 응급실이 아닌 <b>외래 진료</b>입니다. 열, 기침, 구토, 설사처럼 급하지만 중증이 아닌 증상에 이용하세요.</li>
<li>진료 마감 30분~1시간 전에 접수를 마감하는 곳이 많습니다. 출발 전 전화로 접수 가능 여부를 확인하세요.</li>
<li>경련, 의식 저하, 숨쉬기 힘들어함, 입술이 파래짐 같은 증상은 바로 119에 연락하세요.</li></ul>
{other_html}"""
        ld = {"@context":"https://schema.org","@type":"MedicalClinic","name":r["NAME"],"telephone":r["TEL"],
              "address":{"@type":"PostalAddress","streetAddress":r["ADDR"],"addressRegion":SIDO[sc],"addressCountry":"KR"},
              "medicalSpecialty":"Pediatric"}
        if r.get("LAT"): ld["geo"] = {"@type":"GeoCoordinates","latitude":r["LAT"],"longitude":r["LON"]}
        sp = opening_spec(r)
        if sp: ld["openingHoursSpecification"] = sp
        p = f"h/{r['EMOGCODE']}.html"
        desc = f"{SHORT[sc]} {sgg} {r['NAME']} 진료시간" + (f"({summ})" if summ else "") + f", 전화 {r['TEL']}, 주소, 지도."
        write(p, page(f"{r['NAME']} 진료시간·전화번호 | {SHORT[sc]} {sgg} 달빛어린이병원", desc[:155], p, body,
                      [("홈","../"),(SIDO[sc], f"../{SLUG[sc]}/"),(sgg, f"../{SLUG[sc]}/{slugify(sgg)}/"),(r["NAME"],None)], ld))
        urls.append(p)

    # 시군구 / 시도
    for sc, sggs in by_sido.items():
        sl = SLUG[sc]
        for sgg, lst in sggs.items():
            p = f"{sl}/{slugify(sgg)}/"
            body = f"<h1>{esc(SIDO[sc])} {esc(sgg)} 달빛어린이병원 {len(lst)}곳</h1>" \
                   f"<p class='lead'>{esc(sgg)}에서 밤이나 주말·공휴일에 아이가 아플 때 갈 수 있는 소아 진료기관 {len(lst)}곳의 진료시간과 전화번호입니다. '진료중' 표시는 등록된 진료시간 기준이며 실제와 다를 수 있습니다.</p>" \
                   f"<ul class='list'>{''.join(hosp_card(r, '../../') for r in lst)}</ul>" \
                   f"<p><a href='../'>{esc(SIDO[sc])} 전체 보기</a></p>"
            write(p, page(f"{SHORT[sc]} {sgg} 달빛어린이병원 {len(lst)}곳 · 야간·주말 소아과 진료시간",
                          f"{SIDO[sc]} {sgg} 달빛어린이병원 {len(lst)}곳 진료시간, 전화번호, 지도. 지금 진료중인 곳 표시.", p, body,
                          [("홈","../../"),(SIDO[sc],"../"),(sgg,None)]))
            urls.append(p)
        total = sum(len(v) for v in sggs.values())
        links = "".join(f"<li><a href='{slugify(s)}/'>{esc(s)} <span>{len(v)}곳</span></a></li>" for s, v in sorted(sggs.items()))
        allc = "".join(hosp_card(r, "../") for v in sggs.values() for r in v)
        body = f"<h1>{esc(SIDO[sc])} 달빛어린이병원 {total}곳</h1><p class='lead'>{esc(SIDO[sc])}의 야간·휴일 소아 진료기관을 시·군·구별로 정리했습니다.</p><h2>시·군·구별</h2><ul class='grid'>{links}</ul>" \
               f"<h2>전체 목록</h2><ul class='list'>{allc}</ul>"
        p = f"{sl}/"
        write(p, page(f"{SHORT[sc]} 달빛어린이병원 {total}곳 | 야간·주말 진료 소아과 진료시간",
                      f"{SIDO[sc]} 달빛어린이병원 {total}곳의 진료시간, 주소, 전화번호를 시·군·구별로 정리했습니다.", p, body,
                      [("홈","../"),(SIDO[sc],None)]))
        urls.append(p)

    # 홈
    grid = "".join(f"<li><a href='{SLUG[sc]}/'>{SHORT[sc]} <span>{sum(len(v) for v in by_sido[sc].values())}곳</span></a></li>"
                   for sc in SIDO if sc in by_sido)
    n04 = sum(1 for r in rows if r["EMOGBABY"] == "04")
    sd = [{"n": r["NAME"], "a": r["ADDR"], "c": r["EMOGCODE"], "t": r["TEL"], "s": SHORT[r["SIDO"]] + " " + r["SGG"],
           "h": r.get("HOURS") or [], "la": r.get("LAT"), "lo": r.get("LON")} for r in rows]
    json.dump(sd, open(os.path.join(OUT, "search.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    body = f"""<h1>전국 달빛어린이병원 찾기</h1>
<p class="lead">밤이나 주말·공휴일에 아이가 아플 때 응급실 대신 갈 수 있는 소아 진료기관 {n04}곳(취약지 진료기관 포함 {len(rows)}곳)의 진료시간과 전화번호를 모았습니다.</p>
<div class="searchbox"><input id="q" type="search" placeholder="동네·병원 이름 (예: 수원 영통)" autocomplete="off" aria-label="병원 검색">
<button id="near" class="btn" type="button">📍 내 주변 찾기</button></div>
<label class="chk"><input type="checkbox" id="openonly"> 지금 진료중만 보기</label>
<p id="msg" class="small" aria-live="polite"></p><ul id="res" class="list"></ul>
<h2>지역 선택</h2><ul class="grid">{grid}</ul>
<h2>달빛어린이병원이란?</h2>
<p>보건복지부와 시·도가 지정한 병원·의원으로, 평일 밤과 주말·공휴일에 만 18세 이하 아이의 가벼운 증상을 외래로 진료합니다. 응급실보다 대기가 짧고 진료비 부담이 적습니다. 진료시간은 병원마다 다르므로 각 병원 페이지의 시간표를 확인하세요.</p>
<h2>언제 응급실(119)로 가야 하나요?</h2>
<p>경련, 의식 저하, 숨쉬기 힘들어함, 심한 탈수, 생후 3개월 미만 아기의 38℃ 이상 발열처럼 심각해 보이면 달빛어린이병원이 아닌 응급실로 가거나 119에 연락하세요.</p>
<p class="small">'내 주변 찾기'를 누르면 브라우저가 위치 사용 여부를 묻습니다. 위치는 이 기기 안에서 거리 계산에만 쓰이고 어디에도 전송·저장되지 않습니다.</p>"""
    write("", page("전국 달빛어린이병원 찾기 · 지금 진료중인 야간·주말 소아과 " + str(n04) + "곳",
                   "밤·주말·공휴일에 문 여는 전국 달빛어린이병원 진료시간과 전화번호. 내 주변, 지금 진료중인 곳을 바로 찾기.", "", body,
                   jsonld={"@context":"https://schema.org","@type":"WebSite","name":SITE,"url":BASE_URL + "/"}))
    urls.insert(0, "")

    about = f"""<h1>사이트 소개</h1><p>이 사이트는 중앙응급의료센터(E-gen)가 공개하는 달빛어린이병원 목록과 병원별 진료시간을 정기적으로 받아 지역별로 보기 쉽게 정리한 <b>비공식 안내 페이지</b>입니다. 정부나 병원과 관계가 없습니다.</p>
<h2>데이터</h2><ul class="tips"><li>출처: 중앙응급의료센터 E-gen 달빛어린이병원 (www.e-gen.or.kr/moonlight)</li><li>수록: {len(rows)}곳 (달빛어린이병원 {n04}곳 + 취약지 소아 야간·휴일 진료기관)</li><li>기준일: {TODAY}</li>
<li>'진료중' 표시는 등록된 진료시간과 현재 한국 시간을 비교한 것으로, 접수 마감·임시휴진은 반영하지 못합니다.</li></ul>
<p>실제 진료 여부와 시간은 보장하지 않습니다. 방문 전 반드시 병원에 전화로 확인하세요. 정보 오류를 발견하면 GitHub 저장소(github.com/kimgemji/dalbit)의 Issues로 알려 주세요.</p>"""
    write("about.html", page("사이트 소개 | " + SITE, "달빛어린이병원 찾기 사이트 소개와 데이터 출처.", "about.html", about, [("홈","./"),("소개",None)]))
    urls.append("about.html")

    privacy = f"""<h1>개인정보처리방침</h1><p>시행일: 2026-11-29</p>
<h2>1. 수집하는 개인정보</h2><p>이 사이트는 회원가입, 문의 양식이 없으며 이름·연락처 등 개인정보를 직접 수집하지 않습니다.</p>
<h2>2. 위치 정보</h2><p>'내 주변 찾기'를 누르고 브라우저에서 허용한 경우에만 기기의 위치를 읽어, <b>이용자 기기 안에서</b> 병원까지의 거리를 계산하는 데만 사용합니다. 위치는 서버로 전송되거나 저장되지 않습니다.</p>
<h2>3. 호스팅과 접속기록</h2><p>사이트는 GitHub Pages(GitHub, Inc.)에서 제공되며, GitHub는 보안 목적으로 방문자 IP 주소 등 접속기록을 처리할 수 있습니다. 자세한 내용은 GitHub 개인정보처리방침을 참고하세요.</p>
<h2>4. 쿠키와 광고</h2><p>이 사이트는 Google AdSense 광고를 게재합니다(또는 게재를 준비 중입니다). Google을 포함한 제3자 공급업체는 쿠키를 사용해 이용자의 이 사이트 및 다른 사이트 방문 기록을 바탕으로 광고를 게재합니다. Google은 광고 쿠키를 사용해 이용자의 사이트 방문 기록을 바탕으로 Google과 파트너가 광고를 게재할 수 있도록 합니다. 이용자는 <a href="https://adssettings.google.com/" rel="nofollow">Google 광고 설정</a>에서 맞춤 광고를 해제하거나, <a href="https://www.aboutads.info/" rel="nofollow">www.aboutads.info</a>에서 제3자 공급업체의 맞춤 광고 쿠키를 해제할 수 있습니다. 자세한 내용은 <a href="https://policies.google.com/technologies/ads?hl=ko" rel="nofollow">Google 광고 정책</a>을 참고하세요. 이 사이트는 별도의 분석 도구를 사용하지 않습니다.</p>
<h2>5. 문의</h2><p>GitHub 저장소 github.com/kimgemji/dalbit 의 Issues를 이용해 주세요.</p>"""
    write("privacy.html", page("개인정보처리방침 | " + SITE, "달빛어린이병원 찾기 개인정보처리방침.", "privacy.html", privacy, [("홈","./"),("개인정보처리방침",None)]))
    urls.append("privacy.html")

    nf = """<h1>페이지를 찾을 수 없습니다</h1><p>주소가 바뀌었거나 없어진 병원일 수 있습니다.</p><p><a class="btn" href="/dalbit/">처음으로 가서 다시 찾기</a></p>"""
    html404 = page("페이지를 찾을 수 없습니다 | " + SITE, "요청한 페이지가 없습니다.", "404.html", nf)
    html404 = html404.replace('href="./', 'href="/dalbit/').replace('src="./', 'src="/dalbit/').replace('<head>', '<head><meta name="robots" content="noindex">', 1)
    write("404.html", html404)

    sm = ['<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f"<url><loc>{BASE_URL}/{urllib.parse.quote(u)}</loc><lastmod>{TODAY}</lastmod></url>")
    sm.append("</urlset>")
    write("sitemap.xml", "\n".join(sm))
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")
    write("googlee165a3e51b8ea7f9.html", "google-site-verification: googlee165a3e51b8ea7f9.html")
    nh = sum(1 for r in rows if r.get("HOURS"))
    print(f"{len(rows)} hospitals ({nh} with hours), {len(urls)} pages")

if __name__ == "__main__":
    main()
