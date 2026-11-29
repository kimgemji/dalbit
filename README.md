# 달빛어린이병원 찾기

중앙응급의료센터(E-gen) 공개 자료(목록 + 병원별 진료시간·진료과·좌표)로 만드는 정적 사이트.

- 사이트: https://kimgemji.github.io/dalbit/
- 빌드: `python build.py` (E-gen 수집 → `data.json` → `docs/`). 수집 실패 시 저장된 `data.json`으로 빌드. `--offline`은 수집 생략.
- 상세 수집은 서버 부담을 줄이려 순차(1.5초 간격)로 진행, 약 5분.
- 데이터 갱신: E-gen이 GitHub 해외 러너 접속을 막아, 국내 환경(Hark 예약 작업)에서 매일 수집 후 push.
- 점검: `.github/workflows/site-check.yml`이 매일 09:00 KST 전체 URL·데이터 기준일 점검(`scripts/check_site.py`). 실패 시 GitHub 알림 메일.
- 기능: 띄어쓰기 검색, 내 주변(브라우저 내 거리 계산, 위치 전송 없음), 지금 진료중 필터, 병원별 요일 진료시간, 구조화 데이터(MedicalClinic·openingHours·Breadcrumb).
