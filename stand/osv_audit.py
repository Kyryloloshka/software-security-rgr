#!/usr/bin/env python3
"""Аналіз складу ПЗ (SCA) запитами до бази вразливостей OSV.dev.

Застарілі залежності цілі не збираються на сучасному Python, тому pip-audit не
може їх розв'язати. Тут ми звертаємося безпосередньо до тієї самої бази
вразливостей (OSV.dev), з якої дані бере й pip-audit, для кожної зафіксованої
версії пакета. Вивід сумісний за формою зі звітом pip-audit.
"""
import json
import re
import sys

import requests

OSV = "https://api.osv.dev/v1/query"


def parse_requirements(path):
    pins = []
    for line in open(path, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        m = re.match(r"^([A-Za-z0-9_.\-]+)==([A-Za-z0-9_.\-]+)$", line)
        if m:
            pins.append((m.group(1), m.group(2)))
    return pins


def query(name, version):
    body = {"version": version, "package": {"name": name, "ecosystem": "PyPI"}}
    r = requests.post(OSV, json=body, timeout=20)
    r.raise_for_status()
    return r.json().get("vulns", [])


def main():
    req = sys.argv[1]
    out = sys.argv[2]
    deps = []
    for name, version in parse_requirements(req):
        vulns = []
        for v in query(name, version):
            ids = [v["id"]] + v.get("aliases", [])
            cve = next((x for x in ids if x.startswith("CVE-")), v["id"])
            # максимальний CVSS, якщо наведено
            score = None
            for s in v.get("severity", []):
                if s.get("type", "").startswith("CVSS"):
                    score = s.get("score")
            vulns.append({
                "id": v["id"],
                "cve": cve,
                "aliases": v.get("aliases", []),
                "summary": (v.get("summary") or "").strip(),
                "cvss": score,
            })
        deps.append({"name": name, "version": version, "vulns": vulns})
    report = {"dependencies": deps}
    json.dump(report, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    vuln = [d for d in deps if d["vulns"]]
    total = sum(len(d["vulns"]) for d in deps)
    print("SCA (OSV.dev): %d залежностей, %d уразливих, %d записів CVE/GHSA"
          % (len(deps), len(vuln), total))
    for d in vuln:
        ids = ", ".join(sorted({v["cve"] for v in d["vulns"]}))
        print("  %-20s %-10s -> %s" % (d["name"], d["version"], ids))


if __name__ == "__main__":
    main()
