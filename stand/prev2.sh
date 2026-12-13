R=/mnt/d/progs/software-security/rgr/report
rm -f "$R"/preview/*.png
pdftoppm -png -r 90 -f 2 -l 2 "$R/РГР_Аудит_Галямов.pdf" "$R/preview/toc"
