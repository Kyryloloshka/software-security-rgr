export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq graphviz libreoffice-writer fonts-liberation >/tmp/render.log 2>&1
. /opt/venv/bin/activate
pip install -q python-docx graphviz
echo "graphviz: $(dot -V 2>&1)"
echo "soffice: $(soffice --version 2>&1 | head -1)"
python -c "import docx;print('python-docx ok')"
