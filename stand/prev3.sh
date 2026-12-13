R=/mnt/d/progs/software-security/rgr/report
rm -f "$R"/preview/*.png
pdftoppm -png -r 85 -f 6 -l 6 "$R/РГР_Аудит_Галямов.pdf" "$R/preview/a"
pdftoppm -png -r 85 -f 14 -l 14 "$R/РГР_Аудит_Галямов.pdf" "$R/preview/b"
