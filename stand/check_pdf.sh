export DEBIAN_FRONTEND=noninteractive
command -v pdfinfo >/dev/null 2>&1 || apt-get install -y -qq poppler-utils >/dev/null 2>&1
R=/mnt/d/progs/software-security/rgr/report
pdfinfo "$R/РГР_Аудит_Галямов.pdf" | grep -E 'Pages|Page size'
mkdir -p "$R/preview"
pdftoppm -png -r 90 -f 1 -l 2 "$R/РГР_Аудит_Галямов.pdf" "$R/preview/p"
pdftoppm -png -r 90 -f 5 -l 6 "$R/РГР_Аудит_Галямов.pdf" "$R/preview/q"
ls "$R/preview"
