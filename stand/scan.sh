#!/usr/bin/env bash
# Автоматизований аналіз захищеності цілі. Аргумент 1: тег (before|after),
# аргумент 2: каталог із кодом застосунку (target|fixed).
set -u
. /opt/venv/bin/activate
TAG="${1:-before}"
SRCDIR="${2:-target}"
ROOT=/mnt/d/progs/software-security/rgr
SRC="$ROOT/$SRCDIR"
OUT="$ROOT/scan/$TAG"
mkdir -p "$OUT"

echo "### SAST: Bandit ($SRC/app) -> $OUT/bandit.json"
bandit -r "$SRC/app" -f json -o "$OUT/bandit.json" 2>/dev/null
bandit -r "$SRC/app" -f txt  -o "$OUT/bandit.txt"  2>/dev/null
python - "$OUT/bandit.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
from collections import Counter
c=Counter(r["issue_severity"] for r in d["results"])
print("Bandit severities:",dict(c),"total",len(d["results"]))
for r in d["results"]:
    print(" ",r["issue_severity"],r["test_id"],r["filename"].split("/")[-1]+":"+str(r["line_number"]),r["test_name"])
PY

echo "### SAST: Semgrep (p/python,p/flask) -> $OUT/semgrep.json"
semgrep --quiet --config p/python --config p/flask --json -o "$OUT/semgrep.json" "$SRC/app" 2>/dev/null || true
python - "$OUT/semgrep.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
res=d.get("results",[])
print("Semgrep findings:",len(res))
for r in res:
    print(" ",r["extra"]["severity"],r["check_id"].split(".")[-1],r["path"].split("/")[-1]+":"+str(r["start"]["line"]))
PY

echo "### SCA: OSV.dev (-r requirements.txt) -> $OUT/sca.json"
# Застарілі зафіксовані залежності не збираються на сучасному Python, тому pip-audit
# не може їх розв'язати. Запитуємо ту саму базу вразливостей (OSV.dev) напряму.
python "$ROOT/stand/osv_audit.py" "$SRC/app/requirements.txt" "$OUT/sca.json" || true

echo "### Secrets: gitleaks (default ruleset) -> $OUT/gitleaks.json"
docker run --rm -v "$SRC":/scan -v "$OUT":/out zricethezav/gitleaks:latest detect \
  --source=/scan --no-git -f json -r /out/gitleaks.json --exit-code 0 2>/dev/null || true
echo "### Secrets: gitleaks (custom ruleset) -> $OUT/gitleaks-custom.json"
docker run --rm -v "$SRC":/scan -v "$OUT":/out \
  -v "$ROOT/stand/gitleaks-custom.toml":/cfg.toml \
  zricethezav/gitleaks:latest detect --source=/scan --no-git -c /cfg.toml \
  -f json -r /out/gitleaks-custom.json --exit-code 0 2>/dev/null || true
python - "$OUT/gitleaks-custom.json" <<'PY'
import json,sys,os
p=sys.argv[1]
if not os.path.exists(p): print("no custom gitleaks report"); sys.exit(0)
d=json.load(open(p)); print("Secret findings (custom ruleset):",len(d))
for x in d: print("  %s %s:%s"%(x.get("RuleID"),os.path.basename(x.get("File","")),x.get("StartLine")))
PY
python - "$OUT/gitleaks.json" <<'PY'
import json,sys,os
p=sys.argv[1]
if not os.path.exists(p):
    print("no gitleaks report"); sys.exit(0)
d=json.load(open(p))
print("Secret findings:",len(d))
for x in d:
    print("  %s %s:%s  %s"%(x.get("RuleID"),os.path.basename(x.get("File","")),x.get("StartLine"),x.get("Secret","")[:40]))
PY
echo "### done ($TAG)"
