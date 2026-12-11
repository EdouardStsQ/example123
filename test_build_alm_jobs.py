#!/usr/bin/env python3
"""Tests of scripts/build_alm_jobs.py (skill box-alm-jobs): a synthetic Tier 1 ALM folder (Madrid ES + SLB LB, as read
by Devin 2026-12-03) and a target FE run. Standard library only."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPT = ROOT / "scripts/build_alm_jobs.py"
OK = True
TIME = "to_char(sysdate,'RRRR-mm-DD HH24'||CHR(58)||'MI'||CHR(58)||'SS')"


def report(ok, what, detail=""):
    global OK
    print(("✓ " if ok else "✗ ") + what)
    if not ok:
        OK = False
        print("    " + str(detail)[:3000])


def job(name, desc, waits, extra=None):
    o = {"Type": "Job:Script", "DaysKeepActive": "5", "SubApplication": "FINANCIAL_ENGINE", "FileName": name,
         "Host": "tier1host", "FilePath": "/appl/gm/scripts", "CreatedBy": "x000001", "Description": desc,
         "RunAs": "gm", "Application": "G-GBMSA-D-100068124_Des", "Arguments": ["%%$ODATE"],
         "When": {"WeekDays": ["NONE"], "MonthDays": ["ALL"], "MonthDaysCalendar": "LVM25Y1-VS", "DaysRelation": "OR"},
         "eventsToWaitFor": {"Type": "WaitForEvents", "Events": [{"Event": w} for w in waits]},
         "eventsToAdd": {"Type": "AddEvents", "Events": [{"Event": f"{name}-OK"}, {"Event": f"G010014-{name}-OK"},
                                                         {"Event": f"G010012-{name}-OK"}]}}
    o.update(extra or {})
    return o


def fixture(tmp: Path, alm_over=None, unlink_fe=False) -> Path:
    ref = tmp / "ref"
    ref.mkdir(parents=True, exist_ok=True)
    mail = {"IfBase:Folder:CompletionStatus_0": {"Type": "If:CompletionStatus", "CompletionStatus": "NOTOK",
            "Mail_0": {"Type": "Action:Mail", "To": "alm.slb@bank.example", "Subject": "ALM SLB failed",
                       "Message": "check the ALM update"},
            "Action:AddEvent_1": {"Type": "Event:Add", "Event": "GMBX0LB15D10-NOK"}}}
    jobs = {
        "GMBX0ES55D10": job("GMBX0ES55D10", "Update ALM values BOX  - OPCIONES_FX_LATAM", ["GMBX1ES55D06-OK"]),
        "GMBOXES00D07": job("GMBOXES00D07", "Flag ALM values - Madrid", ["GMBX0ES55D10-OK"], {"RunAsDummy": True}),
        "GMBOXLB03D10": job("GMBOXLB03D10", "Update ALM values BOX  - OLD", ["GMBOX0113D01-OK"]),
        "GMBX0LB14D10": job("GMBX0LB14D10", "Update ALM values BOX  - SLB BOOK 14",
                            [f"GMBX{f}LB14D06-OK" for f in (3, 4, 7, 8)]),
        "GMBX0LB15D10": job("GMBX0LB15D10", "Update ALM values BOX  - SLB BOOK 15",
                            [f"GMBX{f}LB15D06-OK" for f in (3, 4, 7, 8)], mail),
        "GMBX0LB99D10": job("GMBX0LB99D10", "Update ALM values BOX  - LB99", ["GMBX3LB99D06-OK"], {"EndDate": "20250707"}),
        "GMBOXLB00D07": job("GMBOXLB00D07", "Flag ALM values - SLB",
                            ["GMBOX0031D04-OK", "GMBOXLB03D10-OK", "GMBX0LB14D10-OK", "GMBX0LB15D10-OK",
                             "GMBX3LB15D04-OK", "GMBX4LB14D04-OK"],
                            {"RunAsDummy": True, "Priority": "Very Low", "FileName": "DUMMY",
                             "When": {"MonthDays": ["NONE"]}}),
    }
    (ref / "alm.json").write_text(json.dumps({"JACD-T1MDALMFIELDS-BOXFE-100068124": {
        "Type": "SimpleFolder", "ControlmServer": "GCB.GCB-D-D023",
        "SiteStandard": "SCIB-SSJAC_D_GR_ALMNXTGN_CIB-BOXFIN", "OrderMethod": "Manual", **jobs}}, indent=2))
    env = tmp / "tier1"
    (env / "unix").mkdir(parents=True, exist_ok=True)
    (env / "db.conf").write_text(
        "GMBX0ES55D10:T:F:PGT_ES.Pkg_GMBatchprocess.f_ExecuteGroup(3015.65, CST_PK_BRANC_MAD, "
        "to_date('$ODATE','YYYYMMDD'), CST_PK_VACIO, CST_PK_DINAMIC, BOX_SYS.PKG_BOXUTILITY.f_getPKByLabel('XES55'))\n"
        "GMBX0LB15D10:T:F:PGT_ES.Pkg_GMBatchprocess.f_ExecuteGroup(3015.65, CST_PK_BRANC_LND, "
        "to_date('$ODATE','YYYYMMDD'), CST_PK_DEP, CST_PK_DINAMIC, BOX_SYS.PKG_BOXUTILITY.f_getPKByLabel('XLB15'))\n")
    for s in ("delete_jobsBX.ksh", "add_new_jobs.ksh"):
        (env / "unix" / s).write_text("#!/bin/ksh\ncd /appl/gm/etc\necho ok\n")
    br = tmp / "runs/NY_SCH/tier2-pre"
    (br / "books").mkdir(parents=True, exist_ok=True)
    (br / "books/books-register.csv").write_text("kind,seq,code,description,pk,status\nbook,1,XNY01,ACPM_XVA_NY,1.4,exists\n"
                                                 "book,2,XNY02,ALCO,2.4,exists\ndummy,0,XNY00,DUMMY,3.4,exists\n")
    fe = br / "fe-jobs/all_20261021_1"
    (fe / "out").mkdir(parents=True, exist_ok=True)
    (fe / "fe-jobs-inputs.json").write_text(json.dumps({
        "target": {"branch_code": "NY_SCH", "token": "NY", "display": "NY", "wrapper_owner": "PGT_NY", "wrapper_args": 5,
                   "branch_const": "CST_PK_BRA_NYSCH", "branch_pk": "20007.4", "dbconf_format": "pgt_prg",
                   "core_call": "PGT_PRG.Pkg_BatchProcess.p_ExecuteGroup", "core_time": TIME,
                   "constant_values": {"CST_PK_VACIO": "0", "CST_PK_DINAMIC": "0"}, "local_group_suffix": ".21",
                   "books_register": str(br / "books/books-register.csv")},
        "controlm": {"folder_name": "JACD-T2USNYFE-BOXFE-100068124", "target_repo": "cib-boxfin-t2usnyfe",
                     "ControlmServer": "GCB.GCB-D-D023", "SiteStandard": "SCIB-SSJAC_D_GR_ALMNXTGN_CIB-BOXFIN",
                     "OrderMethod": "Manual", "Host": "nyhost", "FilePath": "/gmny/scripts", "RunAs": "gmny",
                     "Application": "G-GBMSA-D-100068124_Des", "MonthDaysCalendar": "CALC-USA", "CreatedBy": "x999",
                     "env": {"pre.json": {"Host": "nypre"}}},
        "unix": {"scripts_dir": "/gmny/scripts", "etc_dir": "/gmny/etc", "reference_unix_dir": str(env / "unix"),
                 "reference_etc_dir": "/appl/gm/etc"}}, indent=2))
    fej = {}
    for b, fams in (("01", (1, 3)), ("02", (1, 3, 4))):
        for f in fams:
            for st in ("04", "06"):
                n = f"GMBX{f}NY{b}D{st}"
                fej[n] = job(n, f"step {st}", [])
    fej["GMBX3NY00D01"] = job("GMBX3NY00D01", "queue", [])
    (fe / "out/JACD-T2USNYFE-BOXFE-100068124.json").write_text(json.dumps({"JACD-T2USNYFE-BOXFE-100068124": {
        "Type": "SimpleFolder", **fej}}, indent=2))
    if unlink_fe:
        (fe / "fe-jobs-inputs.json").unlink()
    run = br / "alm-jobs/alm_20261209_1"
    run.mkdir(parents=True, exist_ok=True)
    cfg = {"reference": {"alm_json": str(ref / "alm.json"), "token": "LB", "display": "SLB", "template_book": "15",
                         "flag_job": "GMBOXLB00D07", "env_folder": str(env)},
           "target": {"fe_run": str(fe), "flag_job": "GMBX0NY00D07"},
           "controlm": {"folder_name": "JACD-T2USALMFIELDS-BOXFE-100068124", "target_repo": "cib-boxfin-t2usalmfields",
                        "CreatedBy": "x123456"},
           "dbconf": {"instrument": "VACIO"}, "waits": "all_products", "alerts": {"keep": "all", "recipients": {}}}
    for k, v in (alm_over or {}).items():
        d = cfg
        ks = k.split(".")
        for x in ks[:-1]:
            d = d[x]
        d[ks[-1]] = v
    (run / "alm-jobs-inputs.json").write_text(json.dumps(cfg, indent=2))
    return run


def digest(p: Path) -> str:
    return hashlib.sha256(b"".join(f.read_bytes() for f in sorted(p.rglob("*")) if f.is_file())).hexdigest()


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    run = fixture(tmp / "a")
    fe = tmp / "a/runs/NY_SCH/tier2-pre/fe-jobs/all_20261021_1"
    before = digest(fe)
    r = subprocess.run([sys.executable, str(SCRIPT), str(run)], capture_output=True, text=True)
    od = run / "out"
    fj = od / "JACD-T2USALMFIELDS-BOXFE-100068124.json"
    folder = json.loads(fj.read_text())["JACD-T2USALMFIELDS-BOXFE-100068124"] if fj.exists() else {}
    jobs = {k: v for k, v in folder.items() if isinstance(v, dict)}
    w = lambda j: [e["Event"] for e in jobs.get(j, {}).get("eventsToWaitFor", {}).get("Events", [])]  # noqa: E731
    a = lambda j: [e["Event"] for e in jobs.get(j, {}).get("eventsToAdd", {}).get("Events", [])]  # noqa: E731
    report(r.returncode == 4 and sorted(jobs) == ["GMBX0NY00D07", "GMBX0NY01D10", "GMBX0NY02D10"]
           and folder.get("ControlmServer") == "GCB.GCB-D-D023" and folder.get("Type") == "SimpleFolder",
           "build_alm_jobs: one D10 per target book with FE jobs + the flag job; ES / old / ended jobs not copied; exit 4 "
           "(an alert recipient OPEN)", r.stdout + r.stderr)
    report(w("GMBX0NY01D10") == ["GMBX1NY01D06-OK", "GMBX3NY01D06-OK"]
           and w("GMBX0NY02D10") == ["GMBX1NY02D06-OK", "GMBX3NY02D06-OK", "GMBX4NY02D06-OK"]
           and a("GMBX0NY01D10") == ["GMBX0NY01D10-OK", "G010014-GMBX0NY01D10-OK", "G010012-GMBX0NY01D10-OK"],
           "D10 waits the book's D06 of every product it runs in the FE run (all_products); emits its 3 events",
           {j: (w(j), a(j)) for j in jobs})
    d1 = jobs.get("GMBX0NY01D10", {})
    report(d1.get("Host") == "nyhost" and d1.get("FilePath") == "/gmny/scripts" and d1.get("RunAs") == "gmny"
           and d1.get("CreatedBy") == "x123456" and d1.get("When", {}).get("MonthDaysCalendar") == "CALC-USA"
           and d1.get("FileName") == "GMBX0NY01D10" and d1.get("Description") == "Update ALM values BOX  - ACPM_XVA_NY",
           "job values from the FE run's inputs, CreatedBy from this run, the book's description from the register", d1)
    fl = jobs.get("GMBX0NY00D07", {})
    report(w("GMBX0NY00D07") == ["GMBX0NY01D10-OK", "GMBX0NY02D10-OK", "GMBX1NY01D04-OK", "GMBX3NY01D04-OK",
                                 "GMBX1NY02D04-OK", "GMBX3NY02D04-OK", "GMBX4NY02D04-OK"]
           and fl.get("RunAsDummy") is True and fl.get("Description") == "Flag ALM values - NY"
           and fl.get("FileName") == "DUMMY"
           and a("GMBX0NY00D07")[0] == "GMBX0NY00D07-OK",
           "flag job: a dummy (FileName DUMMY, as the reference) waiting for every D10 and every per-book D04 of the FE "
           "run; SLB -> NY", fl)
    conf = (od / "db.conf.proposal").read_text() if (od / "db.conf.proposal").exists() else ""
    want = ("GMBX0NY01D10:T:P:PGT_PRG.Pkg_BatchProcess.p_ExecuteGroup(3015.65, PGT_NY.PKG_GMBATCHPROCESS.CST_PK_BRA_NYSCH, "
            f"to_date('$ODATE','YYYYMMDD'), NULL, {TIME}, 0, BOX_SYS.PKG_BOXUTILITY.f_getPKByLabel('XNY01'), NULL);")
    report(want in conf and "XNY02" in conf and "GMBX0NY00D07" not in conf and "CST_PK_DEP" not in conf,
           "db.conf: the core call, group 3015.65, instrument NULL (VACIO), the book's label; no line for the flag", conf)
    s = fj.read_text() if fj.exists() else ""
    alerts = (od / "alerts.csv").read_text() if (od / "alerts.csv").exists() else ""
    rep = (od / "report.md").read_text() if (od / "report.md").exists() else ""
    report("alm.slb@bank.example" not in s and "<OPEN: NY_SCH distribution list #1>" in s and "ALM NY failed" in s
           and "GMBX0NY01D10-NOK" in s and "LB15" not in s and "SLB" not in s
           and "alm.slb@bank.example" in alerts and "Action:Mail" in alerts and "Event:Add" in alerts
           and "alm.slb@bank.example" in rep and "**1 OPEN**" in rep and "Juan" in rep,
           "alerts: Tier 1's inventoried (a), all kept (b), the recipient replaced by an OPEN placeholder until the "
           "target's distribution list is given (c); no reference token or text left", alerts + rep[:1500])
    report(digest(fe) == before and (od / "unix/job_unix.sh").exists() and (od / "mapping.csv").exists()
           and "families not in the template's waits, added (the book runs them): 1" in (od / "mapping.csv").read_text(),
           "the FE run is untouched; Unix package and mapping (with the families added / dropped vs the template)")

    run2 = fixture(tmp / "b", {"alerts.recipients": {"alm.slb@bank.example": "alm.ny@bank.example"}})
    r2 = subprocess.run([sys.executable, str(SCRIPT), str(run2)], capture_output=True, text=True)
    s2 = (run2 / "out/JACD-T2USALMFIELDS-BOXFE-100068124.json").read_text() if r2.returncode in (0, 4) else ""
    report(r2.returncode == 0 and "alm.ny@bank.example" in s2 and "OPEN" not in s2,
           "with alerts.recipients given: the target's list, exit 0", r2.stdout + r2.stderr)
    run3 = fixture(tmp / "c", {"reference.template_book": "99"})
    r3 = subprocess.run([sys.executable, str(SCRIPT), str(run3)], capture_output=True, text=True)
    run4 = fixture(tmp / "d", unlink_fe=True)
    r4 = subprocess.run([sys.executable, str(SCRIPT), str(run4)], capture_output=True, text=True)
    run5 = fixture(tmp / "e", {"controlm.CreatedBy": "<ask every run>"})
    r5 = subprocess.run([sys.executable, str(SCRIPT), str(run5)], capture_output=True, text=True)
    report(r3.returncode == 1 and "template-ended" in r3.stderr and r4.returncode == 1 and "fe-run-missing" in r4.stderr
           and r5.returncode == 1 and "controlm.CreatedBy" in r5.stderr,
           "refused: an ended template, no FE run, CreatedBy not given", r3.stderr + r4.stderr + r5.stderr)
    run6 = fixture(tmp / "f", {"waits": "template"})
    r6 = subprocess.run([sys.executable, str(SCRIPT), str(run6)], capture_output=True, text=True)
    j6 = json.loads((run6 / "out/JACD-T2USALMFIELDS-BOXFE-100068124.json").read_text()) if r6.returncode in (0, 4) else {}
    w6 = [e["Event"] for e in j6.get("JACD-T2USALMFIELDS-BOXFE-100068124", {}).get("GMBX0NY02D10", {})
          .get("eventsToWaitFor", {}).get("Events", [])]
    report(w6 == ["GMBX3NY02D06-OK", "GMBX4NY02D06-OK"], "waits: template keeps only the template's families", w6)
    rs = subprocess.run([sys.executable, str(SCRIPT), "--scan", str(tmp / "a/ref/alm.json")], capture_output=True, text=True)
    report(rs.returncode == 0 and "alm.slb@bank.example" in rs.stdout and "GMBX0LB15D10" in rs.stdout,
           "--scan: the alerts of any folder (e.g. the target's FE / ACC folders copied from Tier 1)", rs.stdout)
    (run / ".frozen").write_text("x")
    r7 = subprocess.run([sys.executable, str(SCRIPT), str(run)], capture_output=True, text=True)
    report(r7.returncode == 1 and "run-frozen" in r7.stderr, "a frozen run is refused", r7.stderr)
    print("\nall passed" if OK else "\nFAILURES")
    return 0 if OK else 1


if __name__ == "__main__":
    sys.exit(main())
