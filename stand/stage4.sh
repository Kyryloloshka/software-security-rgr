#!/usr/bin/env bash
. /opt/venv/bin/activate
R=/mnt/d/progs/software-security/rgr
cd "$R/stand"
service docker start >/dev/null 2>&1 || true

# стара БД містить адміна з паролем у відкритому вигляді; прибираємо, щоб
# виправлена версія пересіяла адміна зі стійким гешем
rm -f "$R/fixed/app/test.db"
pip install -q pytest >/dev/null 2>&1

echo "== BUILD + UP: baseline (5050) =="
docker compose -f docker-compose.yml up -d --build >/dev/null 2>&1
echo "== BUILD + UP: fixed (5051) =="
docker compose -f docker-compose.fixed.yml up -d --build >/dev/null 2>&1

wait_ready() {
  for i in $(seq 1 40); do
    c=$(curl -s -o /dev/null -w '%{http_code}' "$1/" 2>/dev/null || echo 000)
    [ "$c" = "200" ] && { echo "  $1 ready (HTTP 200, ${i}s)"; return 0; }
    sleep 1
  done
  echo "  $1 NOT ready (last HTTP $c)"; return 1
}
wait_ready http://127.0.0.1:5050
wait_ready http://127.0.0.1:5051

mkdir -p "$R/scan/proof"
echo; echo "######## ДОКАЗИ ПРОТИ ВИПРАВЛЕНОГО СТЕНДА (5051) — очікувано: вразливості усунено"
sed 's#http://127.0.0.1:5050#http://127.0.0.1:5051#' "$R/stand/proof_exploits.py" > /tmp/proof_fixed.py
python -W ignore /tmp/proof_fixed.py "$R/scan/proof/proof_after.json" 2>/dev/null | grep -E '===|ВЕРДИКТ|Підтверджено'

echo; echo "######## РЕГРЕСІЙНІ ТЕСТИ"
echo "---- baseline (вразливий) : очікувано ПРОВАЛИ ----"
TARGET_BASE=http://127.0.0.1:5050 python -W ignore -m pytest -q "$R/tests/test_security.py" \
  --no-header -p no:cacheprovider 2>&1 | tail -20 | tee "$R/scan/proof/pytest_before.txt"
echo "---- fixed (виправлений) : очікувано УСПІХ ----"
TARGET_BASE=http://127.0.0.1:5051 python -W ignore -m pytest -q "$R/tests/test_security.py" \
  --no-header -p no:cacheprovider 2>&1 | tail -20 | tee "$R/scan/proof/pytest_after.txt"
