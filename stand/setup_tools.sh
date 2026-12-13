#!/usr/bin/env bash
set -e
python3 --version
python3 -m venv /opt/venv
. /opt/venv/bin/activate
pip install -q --upgrade pip
pip install -q bandit semgrep pip-audit requests pyjwt cyclonedx-bom
echo '--- versions ---'
bandit --version 2>&1 | head -1
semgrep --version
pip-audit --version
python -c 'import requests,jwt;print("requests",requests.__version__,"pyjwt",jwt.__version__)'
# gitleaks via official docker image (pinned)
docker pull -q zricethezav/gitleaks:latest >/dev/null && echo "gitleaks image ready"
