#!/usr/bin/env python3
"""달빛어린이병원 정적 사이트 생성기.
중앙응급의료센터(E-gen) 공개 목록을 받아 docs/ 에 HTML을 만든다."""
import json, os, re, html, datetime, urllib.request, urllib.parse, ssl, shutil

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

def fetch():
    ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    rows = []
    for code in SIDO:
        req = urllib.request.Request("https://www.e-gen.or.kr/moonlight/sidoMlEmogList.do",
              data=urllib.parse.urlencode({"loca": code}).encode(), headers={"User-Agent": "Mozilla/5.0"})
        data = json.loads(urllib.request.urlopen(req, context=ctx, timeout=30).read().decode("utf-8"))
        for r in data:
            r["SIDO"] = code
            rows.append(r)
    return rows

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
    depth = path.count("/")
    root = "../" * depth if depth else "./"
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="google-site-verification" content="bl_mXG3A8uHUiEOoLYOzm1Vi39jvPCLZHe239-JB5Bg" />
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="{esc(url)}">
<link rel="stylesheet" href="{root}style.css">{ld}
<!-- ADSENSE: 승인 후 여기에 애드센스 코드 삽입 -->
</head><body><header><a class="logo" href="{root}">🌙 {SITE}</a></header><main>
{crumb_html}{body}
<p class="warn">⚠️ 진료시간·운영 여부는 병원 사정으로 자주 바뀝니다. 방문 전 꼭 전화로 확인하세요. 응급 상황(경련, 의식저하, 호흡곤란 등)은 바로 119.</p>
</main><footer>자료: 중앙응급의료센터(E-gen) 달빛어린이병원 목록 · 기준일 {TODAY} · <a href="{root}about.html">사이트 소개</a></footer></body></html>"""

def hosp_card(r, root):
    kind = "달빛어린이병원" if r["EMOGBABY"] == "04" else "취약지 소아 야간·휴일 진료기관"
    stop = ' <span class="stop">임시중단</span>' if r.get("STOPYN") == "Y" else ""
    return f"""<li class="card"><a class="name" href="{root}h/{r['EMOGCODE']}.html">{esc(r['NAME'])}</a>{stop}
<div class="meta">{kind}</div><div>{esc(r['ADDR'])}</div>
<a class="tel" href="tel:{esc(r['TEL'])}">📞 {esc(r['TEL'])}</a></li>"""

def write(path, content):
    full = os.path.join(OUT, path)
    if full.endswith("/"): full += "index.html"
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(content)

def main():
    global TODAY
    TODAY = datetime.date.today().isoformat()
    rows = fetch()
    if len(rows) < 50:
        raise SystemExit("데이터가 너무 적음, 빌드 중단")
    json.dump(rows, open("data.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copy("style.css", OUT)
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
        body = f"""<h1>{esc(r['NAME'])}</h1>
<p class="lead">{esc(SIDO[sc])} {esc(sgg)}의 {kind}입니다. 평일 밤·주말·공휴일에 만 18세 이하 아이의 가벼운 증상을 외래로 진료합니다.</p>
<table class="info"><tr><th>구분</th><td>{kind}</td></tr><tr><th>주소</th><td>{esc(r['ADDR'])}</td></tr>
<tr><th>전화</th><td><a href="tel:{esc(r['TEL'])}">{esc(r['TEL'])}</a></td></tr></table>
<p class="btns"><a class="btn" href="https://map.kakao.com/?q={q}" rel="nofollow">카카오맵</a>
<a class="btn" href="https://map.naver.com/p/search/{q}" rel="nofollow">네이버지도</a>
<a class="btn" href="https://www.e-gen.or.kr/moonlight/main.do" rel="nofollow">E-gen 진료시간 확인</a></p>
{other_html}"""
        ld = {"@context":"https://schema.org","@type":"MedicalClinic","name":r["NAME"],"telephone":r["TEL"],
              "address":{"@type":"PostalAddress","streetAddress":r["ADDR"],"addressRegion":SIDO[sc],"addressCountry":"KR"},
              "medicalSpecialty":"Pediatric"}
        p = f"h/{r['EMOGCODE']}.html"
        write(p, page(f"{r['NAME']} 진료시간·전화번호 | {SHORT[sc]} {sgg} 달빛어린이병원",
                      f"{SIDO[sc]} {sgg} {r['NAME']} 주소, 전화번호, 지도. 야간·주말 소아 진료 {kind}.", p, body,
                      [("홈","../"),(SIDO[sc], f"../{SLUG[sc]}/"),(sgg, f"../{SLUG[sc]}/{slugify(sgg)}/"),(r["NAME"],None)], ld))
        urls.append(p)

    # 시군구 / 시도
    for sc, sggs in by_sido.items():
        sl = SLUG[sc]
        for sgg, lst in sggs.items():
            p = f"{sl}/{slugify(sgg)}/"
            body = f"<h1>{esc(SIDO[sc])} {esc(sgg)} 달빛어린이병원 {len(lst)}곳</h1>" \
                   f"<p class='lead'>{esc(sgg)}에서 밤이나 주말에 아이가 아플 때 갈 수 있는 소아 진료기관입니다.</p>" \
                   f"<ul class='list'>{''.join(hosp_card(r, '../../') for r in lst)}</ul>" \
                   f"<p><a href='../'>{esc(SIDO[sc])} 전체 보기</a></p>"
            write(p, page(f"{SHORT[sc]} {sgg} 달빛어린이병원 {len(lst)}곳 · 야간·주말 소아과",
                          f"{SIDO[sc]} {sgg} 달빛어린이병원 목록 {len(lst)}곳. 주소, 전화번호, 지도 바로가기.", p, body,
                          [("홈","../../"),(SIDO[sc],"../"),(sgg,None)]))
            urls.append(p)
        total = sum(len(v) for v in sggs.values())
        links = "".join(f"<li><a href='{slugify(s)}/'>{esc(s)} <span>{len(v)}곳</span></a></li>" for s, v in sorted(sggs.items()))
        allc = "".join(hosp_card(r, "../") for v in sggs.values() for r in v)
        body = f"<h1>{esc(SIDO[sc])} 달빛어린이병원 {total}곳</h1><h2>시·군·구별</h2><ul class='grid'>{links}</ul>" \
               f"<h2>전체 목록</h2><ul class='list'>{allc}</ul>"
        p = f"{sl}/"
        write(p, page(f"{SHORT[sc]} 달빛어린이병원 {total}곳 | 야간·주말 진료 소아과 목록",
                      f"{SIDO[sc]} 달빛어린이병원 {total}곳의 주소와 전화번호를 시·군·구별로 정리했습니다.", p, body,
                      [("홈","../"),(SIDO[sc],None)]))
        urls.append(p)

    # 홈
    grid = "".join(f"<li><a href='{SLUG[sc]}/'>{SHORT[sc]} <span>{sum(len(v) for v in by_sido[sc].values())}곳</span></a></li>"
                   for sc in SIDO if sc in by_sido)
    n04 = sum(1 for r in rows if r["EMOGBABY"] == "04")
    search_data = json.dumps([[r["NAME"], r["ADDR"], r["EMOGCODE"]] for r in rows], ensure_ascii=False)
    body = f"""<h1>전국 달빛어린이병원 찾기</h1>
<p class="lead">밤이나 주말에 아이가 아플 때, 응급실 대신 갈 수 있는 소아 진료기관 {n04}곳(취약지 진료기관 포함 {len(rows)}곳)을 지역별로 정리했습니다.</p>
<input id="q" type="search" placeholder="동네·병원 이름으로 검색 (예: 수원, 분당)" autocomplete="off"><ul id="res" class="list"></ul>
<h2>지역 선택</h2><ul class="grid">{grid}</ul>
<h2>달빛어린이병원이란?</h2>
<p>보건복지부와 시·도가 지정한 병원·의원으로, 평일 밤(보통 23시~24시까지)과 주말·공휴일(보통 18시까지)에 만 18세 이하 아이의 가벼운 증상을 외래로 진료합니다. 응급실보다 대기가 짧고 진료비 부담이 적습니다. 열·기침·구토·설사처럼 급하지만 중증은 아닌 경우에 이용하세요.</p>
<script>const D={search_data};const q=document.getElementById('q'),res=document.getElementById('res');
q.addEventListener('input',()=>{{const v=q.value.trim();res.innerHTML='';if(v.length<1)return;
D.filter(d=>d[0].includes(v)||d[1].includes(v)).slice(0,30).forEach(d=>{{res.insertAdjacentHTML('beforeend',`<li class="card"><a class="name" href="h/${{d[2]}}.html">${{d[0]}}</a><div>${{d[1]}}</div></li>`)}});}});</script>"""
    write("", page("전국 달빛어린이병원 찾기 · 야간·주말 소아과 " + str(n04) + "곳",
                   "밤·주말·공휴일에 문 여는 전국 달빛어린이병원 목록. 지역별 주소, 전화번호, 지도.", "", body))
    urls.insert(0, "")

    about = """<h1>사이트 소개</h1><p>이 사이트는 중앙응급의료센터(E-gen)가 공개하는 달빛어린이병원 목록을 매일 자동으로 받아 지역별로 보기 쉽게 정리한 비공식 안내 페이지입니다.</p>
<p>실제 진료 여부와 시간은 보장하지 않습니다. 방문 전 반드시 병원이나 119에 확인하세요.</p>"""
    write("about.html", page("사이트 소개 | " + SITE, "달빛어린이병원 찾기 사이트 소개와 데이터 출처.", "about.html", about, [("홈","./"),("소개",None)]))
    urls.append("about.html")

    sm = ['<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f"<url><loc>{BASE_URL}/{urllib.parse.quote(u)}</loc><lastmod>{TODAY}</lastmod></url>")
    sm.append("</urlset>")
    write("sitemap.xml", "\n".join(sm))
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")
    write("googlee165a3e51b8ea7f9.html", "google-site-verification: googlee165a3e51b8ea7f9.html")
    print(f"{len(rows)} hospitals, {len(urls)} pages")

if __name__ == "__main__":
    main()
