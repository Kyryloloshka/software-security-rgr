. /opt/venv/bin/activate
R=/mnt/d/progs/software-security/rgr
cd "$R/report"
echo "== render diagrams =="
dot -Tpng -Gdpi=140 dfd.gv -o dfd.png && echo "dfd.png $(stat -c%s dfd.png)B"
dot -Tpng -Gdpi=140 attacktree.gv -o attacktree.png && echo "attacktree.png $(stat -c%s attacktree.png)B"
echo "== build docx =="
python "$R/stand/build_report.py" "$R/report/report.md" "$R/report/РГР_Аудит_Галямов.docx" "$R/report"
echo "== convert to pdf =="
cd "$R/report"
soffice --headless --convert-to pdf --outdir "$R/report" "РГР_Аудит_Галямов.docx" 2>&1 | tail -2
ls -la "$R/report"/*.docx "$R/report"/*.pdf
