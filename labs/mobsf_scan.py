"""
LAB 8 : MobSF static analysis of the Conversations APK we built.

Drives MobSF 4.5.2 through its REST API so the scan is reproducible from
the command line rather than clicked through the web UI. MobSF must
already be running (http://127.0.0.1:8000); its REST API key is printed
on first start and stored in ~/.MobSF/.

  python mobsf_scan.py <apk-path>
"""
import json
import os
import sys
import time

import requests

MOBSF = "http://127.0.0.1:8000"
APIKEY = os.environ.get(
    "MOBSF_API_KEY",
    "86cad77a03bed0662d250f3ebee63cd849205fd5cb1480fcb5869bf567073fea",
)
HEADERS = {"X-Mobsf-Api-Key": APIKEY}
OUTDIR = r"D:\SecureMessagingProject\evidence\apk-analysis"


def upload(apk):
    print(f"[1] uploading {os.path.basename(apk)} "
          f"({os.path.getsize(apk)/1024/1024:.1f} MB)")
    with open(apk, "rb") as fh:
        files = {"file": (os.path.basename(apk), fh,
                          "application/vnd.android.package-archive")}
        r = requests.post(f"{MOBSF}/api/v1/upload", files=files,
                          headers=HEADERS, timeout=600)
    r.raise_for_status()
    data = r.json()
    print(f"    hash      : {data['hash']}")
    print(f"    scan_type : {data['scan_type']}")
    return data


def scan(meta):
    print("[2] scanning - JADX decompilation of a 44 MB APK takes a few minutes")
    t0 = time.time()
    r = requests.post(f"{MOBSF}/api/v1/scan", data={
        "scan_type": meta["scan_type"],
        "file_name": meta["file_name"],
        "hash": meta["hash"],
    }, headers=HEADERS, timeout=3600)
    r.raise_for_status()
    print(f"    completed in {time.time()-t0:.0f}s")
    return r.json()


def summarise(rep):
    os.makedirs(OUTDIR, exist_ok=True)
    full = os.path.join(OUTDIR, "mobsf-report.json")
    with open(full, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, indent=2)
    print(f"[3] full report written to {full} "
          f"({os.path.getsize(full)/1024:.0f} KB)")

    lines = []

    def w(s=""):
        lines.append(s)
        print(s)

    w()
    w("#" * 70)
    w("# MobSF STATIC ANALYSIS SUMMARY")
    w(f"# app     : {rep.get('app_name')}  {rep.get('version_name')}")
    w(f"# package : {rep.get('package_name')}")
    w(f"# sha256  : {rep.get('sha256')}")
    w(f"# MobSF   : {rep.get('version')}")
    w("#" * 70)
    w()

    sec = rep.get("appsec", {})
    w("[1] MobSF SECURITY SCORE")
    w(f"    security score : {sec.get('security_score')} / 100")
    w(f"    grade          : {sec.get('grade')}")
    for band in ("high", "warning", "info", "secure", "hotspot"):
        w(f"    {band:<8} findings : {len(sec.get(band, []))}")
    w()

    w("[2] HIGH-SEVERITY FINDINGS")
    high = sec.get("high", [])
    if not high:
        w("    none")
    for f in high:
        w(f"    - {f.get('title')}")
        d = (f.get('description') or '').strip().replace("\n", " ")
        w(f"      {d[:150]}")
    w()

    w("[3] WARNINGS")
    for f in sec.get("warning", [])[:12]:
        w(f"    - {f.get('title')}")
    w()

    w("[4] CERTIFICATE / SIGNING")
    for line in (rep.get("certificate_analysis", {})
                 .get("certificate_info", "")).splitlines()[:14]:
        if line.strip():
            w(f"    {line.strip()}")
    w()

    w("[5] DANGEROUS PERMISSIONS")
    perms = rep.get("permissions", {})
    dang = [(k, v) for k, v in perms.items()
            if v.get("status") == "dangerous"]
    w(f"    {len(dang)} dangerous of {len(perms)} requested")
    for k, v in sorted(dang):
        w(f"    - {k}")
        w(f"        {v.get('description', '')[:110]}")
    w()

    w("[6] CODE ANALYSIS - top findings by severity")
    code = rep.get("code_analysis", {}).get("findings", {})
    ranked = sorted(code.items(),
                    key=lambda kv: {"high": 0, "warning": 1,
                                    "info": 2, "secure": 3}
                    .get(kv[1].get("metadata", {}).get("severity"), 4))
    for name, body in ranked[:14]:
        md = body.get("metadata", {})
        nfiles = len(body.get("files", {}))
        w(f"    [{md.get('severity','?'):<7}] {md.get('description','')[:95]}")
        w(f"              cwe={md.get('cwe','-')}  files={nfiles}")
    w()

    w("[7] NETWORK SECURITY CONFIG")
    for item in rep.get("network_security", {}).get("network_findings", []):
        w(f"    [{item.get('severity')}] {item.get('description')}")
        for s in item.get("scope", [])[:4]:
            w(f"        scope: {s}")
    w()

    w("[8] TRACKERS / MALWARE")
    trk = rep.get("trackers", {})
    w(f"    trackers detected : {trk.get('detected_trackers', 0)}")
    w()
    w("#" * 70)

    log = os.path.join(r"D:\SecureMessagingProject\evidence\logs",
                       "lab8-mobsf-static.log")
    with open(log, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"\nsummary written to {log}")
    # The report JSON calls it md5, not hash - the upload response uses "hash".
    return rep.get("md5") or rep.get("hash")


if __name__ == "__main__":
    apk = sys.argv[1]
    meta = upload(apk)
    report = scan(meta)
    h = summarise(report)
    # The checksum is a path segment, not a query parameter - a ?checksum=
    # URL returns MobSF's "Not Found" page rather than the report.
    print(f"\nweb report : {MOBSF}/static_analyzer/{h}/")
    print(f"scorecard  : {MOBSF}/appsec_dashboard/{h}/")
