. /opt/venv/bin/activate
R=/mnt/d/progs/software-security/rgr
service docker start >/dev/null 2>&1 || true
echo "######## СКАН ПІСЛЯ (виправлений код)"
bash "$R/stand/scan.sh" after fixed 2>&1 | grep -vE 'Warning|warn'
echo; echo "######## SCA після оновлення залежностей (requirements-upgraded.txt)"
python "$R/stand/osv_audit.py" "$R/fixed/app/requirements-upgraded.txt" "$R/scan/after/sca-upgraded.json"
