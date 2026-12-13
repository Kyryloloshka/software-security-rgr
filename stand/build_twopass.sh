#!/usr/bin/env bash
. /opt/venv/bin/activate
R=/mnt/d/progs/software-security/rgr
DOCX="$R/report/РГР_Аудит_Галямов.docx"
PDF="$R/report/РГР_Аудит_Галямов.pdf"
MAP="$R/report/pagemap.json"
cd "$R/report"

echo "== pass 1 (без номерів) =="
rm -f "$MAP"
python "$R/stand/build_report.py" "$R/report/report.md" "$DOCX" "$R/report"
soffice --headless --convert-to pdf --outdir "$R/report" "$DOCX" >/dev/null 2>&1

echo "== детекція сторінок заголовків =="
python - "$R/report/report.md" "$PDF" "$MAP" <<'PY'
import sys, json, subprocess, re
md, pdf, out = sys.argv[1], sys.argv[2], sys.argv[3]
# заголовки
heads=[]
inc=False
for line in open(md,encoding='utf-8'):
    s=line.strip()
    if s.startswith('```'): inc=not inc; continue
    if inc: continue
    if s.startswith('## '): heads.append((s[3:].strip(),2))
    elif s.startswith('# '): heads.append((s[2:].strip(),1))
# текст за сторінками
npag=int(re.search(r'Pages:\s+(\d+)', subprocess.check_output(['pdfinfo',pdf]).decode()).group(1))
pagetext=[]
for i in range(1,npag+1):
    t=subprocess.check_output(['pdftotext','-f',str(i),'-l',str(i),pdf,'-']).decode('utf-8','ignore')
    pagetext.append(t)
def norm(x): return re.sub(r'\s+',' ',x).strip().lower()
pages={}
for title,lvl in heads:
    disp=(title.upper() if lvl==1 else title)
    key=norm(disp)
    found=0
    for i in range(2,npag):  # з 3-ї сторінки (індекс 2): пропускаємо титул і зміст
        if key in norm(pagetext[i]):
            found=i+1; break
    pages[title]=found
json.dump(pages,open(out,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
miss=[t for t,p in pages.items() if not p]
print("заголовків:",len(heads),"знайдено:",sum(1 for p in pages.values() if p),"не знайдено:",miss[:5])
PY

echo "== pass 2 (з номерами) =="
python "$R/stand/build_report.py" "$R/report/report.md" "$DOCX" "$R/report" "$MAP"
soffice --headless --convert-to pdf --outdir "$R/report" "$DOCX" >/dev/null 2>&1
pdfinfo "$PDF" | grep -E 'Pages|Page size'
rm -f preview/*.png
pdftoppm -png -r 85 -f 2 -l 2 "$PDF" preview/toc
echo done
