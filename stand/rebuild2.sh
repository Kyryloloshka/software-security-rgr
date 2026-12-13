. /opt/venv/bin/activate
R=/mnt/d/progs/software-security/rgr
python "$R/stand/build_report.py" "$R/report/report.md" "$R/report/РГР_Аудит_Галямов.docx" "$R/report"
cd "$R/report"
soffice --headless --convert-to pdf --outdir "$R/report" "РГР_Аудит_Галямов.docx" >/dev/null 2>&1
pdfinfo "РГР_Аудит_Галямов.pdf" | grep Pages
rm -f preview/*.png
pdftoppm -png -r 80 -f 1 -l 3 "РГР_Аудит_Галямов.pdf" preview/t
ls preview
