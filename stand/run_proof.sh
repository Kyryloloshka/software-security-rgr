. /opt/venv/bin/activate
cd /mnt/d/progs/software-security/rgr/stand
systemctl is-active docker >/dev/null 2>&1 || service docker start >/dev/null 2>&1
docker compose up -d >/dev/null 2>&1
# wait for readiness
for i in $(seq 1 30); do
  code=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:5050/ 2>/dev/null || echo 000)
  [ "$code" = "200" ] && break
  sleep 1
done
echo "readiness: HTTP $code after ${i}s"
mkdir -p /mnt/d/progs/software-security/rgr/scan/proof
echo "== baseline customers in DB =="
python - <<'PY'
import requests, jwt, datetime, warnings
warnings.filterwarnings("ignore")
now=datetime.datetime.utcnow()
tok=jwt.encode({"user":"a","exp":now+datetime.timedelta(minutes=60),"nbf":now,"iss":"we45","iat":now},"secret",algorithm="HS256")
for i in range(1,7):
    r=requests.post("http://127.0.0.1:5050/fetch/customer",json={"id":i},headers={"Authorization":tok},timeout=10)
    print(i, r.status_code, r.text[:90])
PY
echo "== proof run =="
python -W ignore proof_exploits.py /mnt/d/progs/software-security/rgr/scan/proof/proof.json
