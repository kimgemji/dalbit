#!/usr/bin/env bash
# 국내 환경에서 실행: E-gen 수집 → 빌드 → 변경 있으면 커밋·푸시. 월요일엔 병원별 상세(진료시간)까지 재수집.
set -euo pipefail
cd "$(dirname "$0")/.."
git pull -q --rebase origin main
if [ "$(TZ=Asia/Seoul date +%u)" != "1" ]; then export SKIP_DETAIL=1; fi
python3 build.py
git add -A
if git diff --cached --quiet -- data.json; then
  git reset -q; git checkout -q -- . ; echo "NO_CHANGE"
else
  git -c user.name=kimgemji -c user.email=kimgemji@users.noreply.github.com commit -qm "data: E-gen 갱신 $(TZ=Asia/Seoul date +%F)"
  git push -q origin main; echo "PUSHED"; sleep 120  # Pages 배포 대기
fi
python3 scripts/check_site.py || true
