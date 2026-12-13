. /opt/venv/bin/activate
R=/mnt/d/progs/software-security/rgr
python "$R/stand/build_report.py" "$R/report/report.md" "$R/report/РГР_Аудит_Галямов.docx" "$R/report"
cd "$R/report"
soffice --headless --convert-to pdf --outdir "$R/report" "РГР_Аудит_Галямов.docx" >/dev/null 2>&1
pdfinfo "РГР_Аудит_Галямов.pdf" | grep -E 'Pages|Page size'
rm -f preview/*.png
pdftoppm -png -r 90 -f 3 -l 4 "РГР_Аудит_Галямов.pdf" preview/r
pdftoppm -png -r 90 -f 11 -l 12 "РГР_Аудит_Галямов.pdf" preview/s
ls preview
