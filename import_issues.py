"""Creates one GitHub issue for each requirement, test case and change request of issues.json."""
import json, re, subprocess, time

D = json.load(open("issues.json", encoding="utf-8"))


def gh(*args):
    out = subprocess.run(["gh", *args], capture_output=True, text=True)
    if out.returncode:
        raise SystemExit(out.stderr)
    return out.stdout.strip()


def create(title, body, labels):
    url = gh("issue", "create", "--title", title, "--body", body, *[x for l in labels for x in ("--label", l)])
    time.sleep(2)
    return int(url.rsplit("/", 1)[1])


if gh("issue", "list", "--state", "all", "--limit", "1"):
    raise SystemExit("Issues already exist, nothing imported.")

for name, color in [("FR", "1f6feb"), ("AI", "8957e5"), ("NFR", "0e8a16"), ("constraint", "6e7681"), ("must", "b60205"), ("should", "d9730d"),
                    ("could", "bf8700"), ("test-case", "0b7285"), ("change-request", "a371f7"), ("approved", "238636")]:
    gh("label", "create", name, "--color", color, "--force")

num = {}
for r in D["requirements"]:
    r["body"] = (f"**Requirement:** {r['text']}\n\n**Fit criterion:** {r['fit']}\n\n| Field | Value |\n|---|---|\n| Source | {r['source']} |\n"
                 f"| Priority | {r['prio']} |\n| Use case | {r['uc']} |\n| User story | {r['us'] or '–'} |\n| Version | 2.0 |\n")
    num[r["id"]] = create(f"{r['id']} {r['title']}", r["body"], [r["type"], r["prio"].lower()])
for t in D["tests"]:
    num[t["id"]] = create(f"{t['id']} Test: {t['title']}", f"Verifies {t['req']}: #{num[t['req']]}\n\n**Preconditions:** {t['pre']}\n\n**Steps:** {t['steps']}\n\n"
                          f"**Test data:** {t['data']}\n\n**Expected result:** {t['exp']}\n\n**Status:** specified, not executed (no system exists yet)", ["test-case"])
for r in D["requirements"]:
    link = f"#{num[r['tc']]}" if r["tc"] else f"later ({r['prio']})"
    gh("issue", "edit", str(num[r["id"]]), "--body", r["body"] + f"| Test case | {link} |\n")
    time.sleep(1)
for c in D["changes"]:
    links = " ".join(f"#{num[i]}" for i in re.findall(r"(?:FR|NFR|AI|TC)-\d\d", c["affects"]))
    n = create(f"{c['id']} {c['title']}", f"**Requested by:** {c['by']}\n\n**Affected (impact analysis):** {c['affects']}\n\n**Linked issues:** {links or 'all requirements'}\n\n"
               f"**Effort and risk:** {c['risk']}\n\n**Decision:** approved, done in version {c['version']}", ["change-request", "approved"])
    gh("issue", "close", str(n), "--reason", "completed")
print(len(num), "requirements and tests,", len(D["changes"]), "change requests")
