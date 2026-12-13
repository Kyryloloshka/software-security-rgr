import json,os
R="/mnt/d/progs/software-security/rgr/scan"
def L(p):
    return json.load(open(p,encoding="utf-8"))
print("### BANDIT before/after")
for t in ("before","after"):
    d=L(f"{R}/{t}/bandit.json")["results"]
    from collections import Counter
    c=Counter(r["issue_severity"] for r in d)
    print(t, dict(c), "total", len(d))
print("\n### BANDIT before detail")
for r in L(f"{R}/before/bandit.json")["results"]:
    print(f'  {r["issue_severity"]:6} {r["test_id"]} L{r["line_number"]:>3} {r["test_name"]}')
print("\n### SEMGREP before/after")
for t in ("before","after"):
    d=L(f"{R}/{t}/semgrep.json")["results"]
    print(t,"total",len(d))
    for r in d:
        print(f'   {r["extra"]["severity"]:8} {r["check_id"].split(".")[-1]:28} L{r["start"]["line"]}')
print("\n### SCA before/after(code)/upgraded")
for name,p in (("before",f"{R}/before/sca.json"),("after-code",f"{R}/after/sca.json"),("upgraded",f"{R}/after/sca-upgraded.json")):
    d=L(p)["dependencies"]; v=[x for x in d if x["vulns"]]; tot=sum(len(x["vulns"]) for x in d)
    print(f'  {name:10} deps={len(d):2} vuln={len(v):2} records={tot}')
print("\n### SECRETS custom before/after")
for t in ("before","after"):
    print(" ",t,len(L(f"{R}/{t}/gitleaks-custom.json")))
print("\n### PROOF before (confirmed)")
for e in L(f"{R}/proof/proof.json"):
    print(f'  {e["vuln"]} {e["cwe"]:8} {e["verdict"][:40]}')
