. /opt/venv/bin/activate
cd /mnt/d/progs/software-security/rgr/target/app
echo "=== --no-deps text ==="
pip-audit -r requirements.txt --no-deps --progress-spinner off 2>&1 | head -45
echo "exit=${PIPESTATUS[0]}"
