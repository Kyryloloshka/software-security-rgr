import math
AV={"N":0.85,"A":0.62,"L":0.55,"P":0.2};AC={"L":0.77,"H":0.44};UI={"N":0.85,"R":0.62}
PR_U={"N":0.85,"L":0.62,"H":0.27};PR_C={"N":0.85,"L":0.68,"H":0.5};CIA={"H":0.56,"L":0.22,"N":0.0}
def ru(x):return math.ceil(x*10)/10
def score(vec):
 m=dict(p.split(":") for p in vec.replace("CVSS:3.1/","").split("/"))
 sc=m["S"]=="C";pr=(PR_C if sc else PR_U)[m["PR"]]
 iss=1-(1-CIA[m["C"]])*(1-CIA[m["I"]])*(1-CIA[m["A"]])
 imp=(7.52*(iss-0.029)-3.25*(iss-0.02)**15) if sc else 6.42*iss
 ex=8.22*AV[m["AV"]]*AC[m["AC"]]*pr*UI[m["UI"]]
 if imp<=0:return 0.0
 return ru(min((1.08 if sc else 1.0)*(imp+ex),10))
for name,v in [
 ("V1 JWT-no-verify","CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N"),
 ("V2 forged-token","CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:L/A:N"),
 ("V3 flask-secret","CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N"),
 ("V4 sqli","CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:L/A:N"),
 ("V5 ssti-rce","CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"),
 ("V6 yaml-rce","CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"),
 ("V7 md5","CVSS:3.1/AV:L/AC:H/PR:N/UI:N/S:U/C:L/I:N/A:N"),
]:
 print("%-20s %4s  %s"%(name,score(v),v))
