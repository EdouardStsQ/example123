#!/usr/bin/env python3
"""Tests of scripts/build_check_jobs.py (skill box-check-jobs): synthetic Tier 1 financial check and ACC check folders
(Madrid ES + SLB LB, as read by Devin 2026-12-10) and a target's FE / ACC / ALM runs. Standard library only."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPT = ROOT / "scripts/build_check_jobs.py"
OK = True


def report(ok, what, detail=""):
    global OK
    print(("✓ " if ok else "✗ ") + what)
    if not ok:
        OK = False
        print("    " + str(detail)[:3000])


def job(name, desc, waits, dummy=True, extra=None):
    o = {"Type": "Job:Script", "FileName": "DUMMY" if dummy else f"{name}.ksh", "Host": "tier1host",
         "FilePath": "/appl/gm/scripts", "CreatedBy": "x000001", "Description": desc, "RunAs": "gm",
         "Application": "G-GBMSA-D-100068124_Des",
         "When": {"MonthDays": ["ALL"], "MonthDaysCalendar": "LVM25Y1-VS"},
         "eventsToWaitFor": {"Type": "WaitForEvents", "Events": [{"Event": w} for w in waits]},
         "eventsToAdd": {"Type": "AddEvents", "Events": [{"Event": f"{name}-OK"}, {"Event": f"G010014-{name}-OK"},
                                                         {"Event": f"G010012-{name}-OK"}]}}
    if dummy:
        o.update({"RunAsDummy": True, "Priority": "Very Low"})
    o.update(extra or {})
    return o


def folder(path: Path, name: str, jobs: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({name: {"Type": "SimpleFolder", "ControlmServer": "GCB.GCB-D-D023",
                                       "SiteStandard": "SCIB-SSJAC_D_GR_ALMNXTGN_CIB-BOXFIN", "OrderMethod": "Manual",
                                       **jobs}}, indent=2))


def fixture(tmp: Path, mesh="financialcheck", over=None) -> Path:
    ref = tmp / "ref"
    folder(ref / "fin.json", "JACD-T1MDFINANCIALCHECK-BOXFE-100068124", {
        "GMBX0LCSAD01": job("GMBX0LCSAD01", "BOX Log Report Online", [], False,
                            {"FileName": "Report_Deal_Properties_BOX.ksh", "RerunSpecificTimes": {"At": ["1000", "1700"]}}),
        "GMBX0LCSAD02": job("GMBX0LCSAD02", "BOX Log Report Batch", ["GMBOXES00D07-OK", "GMBOXLB00D07-OK"], False,
                            {"FileName": "Report_BO_Validated_BOX.ksh"}),
        "GMBX0STADD01": job("GMBX0STADD01", "BOX Automation Stadistics_Tables_BOX", [], False,
                            {"FileName": "Stadistics_Tables_BOX.ksh"}),
        "GMBOX0113D01": job("GMBOX0113D01", "BOX FINANCIAL CHECK - Madrid - Depos", ["GMBX1ES55D06-OK"]),
        "GMBOX0113D02": job("GMBOX0113D02", "BOX FINANCIAL CHECK - SLB - Depos", ["GMBOX0031D06-OK", "GMBX1LB14D06-OK",
                                                                               "GMBX1LB15D06-OK"]),
        "GMBX3ES00D04": job("GMBX3ES00D04", "BOX FINANCIAL CHECK - Madrid - IRS", ["GMBX3ES55D06-OK"]),
        "GMBX3LB00D04": job("GMBX3LB00D04", "BOX FINANCIAL CHECK - SLB - IRS", ["GMBX3LB14D06-OK", "GMBX3LB15D06-OK"]),
        "GMBX5LB00D04": job("GMBX5LB00D04", "BOX FINANCIAL CHECK - SLB - CFM", ["GMBX5LB15D06-OK"]),
    })
    folder(ref / "acc.json", "JACD-T1MDACCCHECK-BOXAC-100068125", {
        "BOX_ACCOUNTNG_GENERAL_MD_IRS": job("BOX_ACCOUNTNG_GENERAL_MD_IRS", "Accounting general MD IRS", ["GMBX3ES55D07-OK"]),
        "BOX_ACCOUNTNG_GENERAL_SLB_IRS": job("BOX_ACCOUNTNG_GENERAL_SLB_IRS", "Accounting general SLB IRS",
                                             ["GMBX3LB14D07-OK", "GMBX3LB15D07-OK"]),
        "GMBOX1LB00D05": job("GMBOX1LB00D05", "MTM check depos", ["GMBOX0031D03-OK", "GMBX1LB15D08-OK"]),
        "GMBX3LB00D05": job("GMBX3LB00D05", "MTM check IRS", ["GMBX3LB15D09-OK"]),
        "GMBX7SPECD01": job("GMBX7SPECD01", "Tactic OTC", [], False),
    })
    br = tmp / "runs/NY_SCH/tier2-pre"
    fe, acc, alm = br / "fe-jobs/all_1", br / "acc-jobs/mbj_1", br / "alm-jobs/alm_1"
    (fe / "fe-jobs-inputs.json").parent.mkdir(parents=True, exist_ok=True)
    (fe / "fe-jobs-inputs.json").write_text(json.dumps({"controlm": {
        "folder_name": "JACD-T2USNYFE-BOXFE-100068124", "ControlmServer": "GCB.GCB-D-D023", "Host": "nyhost",
        "FilePath": "/gmny/scripts", "RunAs": "gmny", "Application": "G-GBMSA-D-100068124_Des",
        "MonthDaysCalendar": "CALC-USA", "CreatedBy": "x999"}}))
    fj, aj = {}, {}
    for b, fams in (("01", (1, 3)), ("02", (1, 3, 4))):
        for f in fams:
            fj[f"GMBX{f}NY{b}D06"] = job(f"GMBX{f}NY{b}D06", "d06", [], False)
            for st in ("07", "09") + (("08",) if f == 1 else ()):
                aj[f"GMBX{f}NY{b}D{st}"] = job(f"GMBX{f}NY{b}D{st}", "acc", [], False)
    folder(fe / "out/JACD-T2USNYFE-BOXFE-100068124.json", "JACD-T2USNYFE-BOXFE-100068124", fj)
    folder(acc / "out/JACD-T2USNYAC-BOXAC-100068125.json", "JACD-T2USNYAC-BOXAC-100068125", aj)
    folder(alm / "out/JACD-T2USALMFIELDS-BOXFE-100068124.json", "JACD-T2USALMFIELDS-BOXFE-100068124",
           {"GMBX0NY00D07": job("GMBX0NY00D07", "Flag ALM values - NY", [])})
    run = br / f"check-jobs/{mesh}_1"
    run.mkdir(parents=True, exist_ok=True)
    fin = mesh == "financialcheck"
    cfg = {"mesh": mesh,
           "reference": {"folder_json": str(ref / ("fin.json" if fin else "acc.json")), "token": "LB", "display": "SLB"},
           "target": {"branch_code": "NY_SCH", "token": "NY", "display": "NY"},
           "sources": {"fe_run": str(fe), "acc_run": str(acc), "alm_run": str(alm)},
           "controlm": {"folder_name": "JACD-T2USNYFINANCIALCHECK-BOXFE-100068124" if fin else
                        "JACD-T2USNYACCCHECK-BOXAC-100068125", "target_repo": "cib-boxfin-nyfinancialcheck",
                        "CreatedBy": "x123456"},
           "renames": {"GMBOX0113D02": "GMBX1NY00D04"} if fin else {"GMBOX1LB00D05": "GMBX1NY00D05"},
           "csa_reports": {"names": {}, "batch_waits": ["GMBX0NY00D07"]}}
    for k, v in (over or {}).items():
        d = cfg
        ks = k.split(".")
        for x in ks[:-1]:
            d = d[x]
        d[ks[-1]] = v
    (run / "check-jobs-inputs.json").write_text(json.dumps(cfg, indent=2))
    return run


def load(run: Path):
    p = next((run / "out").glob("JACD-*.json"), None)
    if not p:
        return {}
    f = next(iter(json.loads(p.read_text()).values()))
    return {k: v for k, v in f.items() if isinstance(v, dict)}


def waits(jobs, j):
    return [e["Event"] for e in jobs.get(j, {}).get("eventsToWaitFor", {}).get("Events", [])]


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    run = fixture(tmp / "a")
    r = subprocess.run([sys.executable, str(SCRIPT), str(run)], capture_output=True, text=True)
    jobs = load(run)
    rep = (run / "out/report.md").read_text() if (run / "out/report.md").exists() else ""
    report(r.returncode == 4 and sorted(jobs) == ["GMBX1NY00D04", "GMBX3NY00D04"]
           and waits(jobs, "GMBX1NY00D04") == ["GMBX1NY01D06-OK", "GMBX1NY02D06-OK"]
           and waits(jobs, "GMBX3NY00D04") == ["GMBX3NY01D06-OK", "GMBX3NY02D06-OK"]
           and jobs["GMBX3NY00D04"]["Description"] == "BOX FINANCIAL CHECK - NY - IRS"
           and jobs["GMBX3NY00D04"].get("RunAsDummy") is True and jobs["GMBX3NY00D04"]["Host"] == "nyhost"
           and jobs["GMBX3NY00D04"]["FileName"] == "DUMMY"
           and jobs["GMBX3NY00D04"]["CreatedBy"] == "x123456"
           and [e["Event"] for e in jobs["GMBX3NY00D04"]["eventsToAdd"]["Events"]] ==
           ["GMBX3NY00D04-OK", "G010014-GMBX3NY00D04-OK", "G010012-GMBX3NY00D04-OK"],
           "financial check: one barrier per product the target runs (legacy depos renamed), waiting every target book's "
           "D06; Madrid's not copied; SLB -> NY; target job values; exit 4 while questions are open", r.stdout + r.stderr)
    report("GMBX5LB00D04" in rep and "runs none of its products" in rep and "csa_reports.names.GMBX0LCSAD02" in rep
           and "csa_reports.recipients" in rep and "csa_reports.calendar_pk" in rep and "csa_reports.bpm_owner" in rep
           and "csa_reports.fx_option_check" in rep and "csa_reports.smtp_relay" in rep
           and not (run / "out/reports-shell.proposal").exists(),
           "a product the target does not run is listed, not built; every CSA question is in the report until answered; "
           "the CSA jobs are not built without their names", rep)
    run2 = fixture(tmp / "b", over={"csa_reports.names": {"GMBX0LCSAD01": "GMBX0NYCSD01", "GMBX0LCSAD02": "GMBX0NYCSD02",
                                                           "GMBX0STADD01": "SKIP"},
                                    "csa_reports.online_times": ["0900", "1600"], "csa_reports.recipients": "given",
                                    "csa_reports.smtp_relay": "given", "csa_reports.calendar_pk": "83.4",
                                    "csa_reports.fx_option_check": "keep", "csa_reports.bpm_owner": "given"})
    r2 = subprocess.run([sys.executable, str(SCRIPT), str(run2)], capture_output=True, text=True)
    j2 = load(run2)
    sh = (run2 / "out/reports-shell.proposal").read_text() if (run2 / "out/reports-shell.proposal").exists() else ""
    report(r2.returncode == 0 and waits(j2, "GMBX0NYCSD02") == ["GMBX0NY00D07-OK"]
           and j2.get("GMBX0NYCSD01", {}).get("RerunSpecificTimes", {}).get("At") == ["0900", "1600"]
           and "GMBX0STADD01" not in j2 and "GMBX0NYCSD02:Y:bin:Report_BO_Validated_BOX.ksh $ODATE" in sh
           and j2["GMBX0NYCSD02"]["Host"] == "nyhost",
           "CSA report jobs once named: the batch waits the target's ALM flag, the online at the target's times, the "
           "statistics job skipped; their registration lines proposed; exit 0", r2.stdout + r2.stderr + sh)
    run3 = fixture(tmp / "c", over={"csa_reports.names": {"GMBX0LCSAD02": "GMBX0LCSAD02"}})
    r3 = subprocess.run([sys.executable, str(SCRIPT), str(run3)], capture_output=True, text=True)
    report(r3.returncode == 1 and "name-clash" in r3.stderr,
           "a target name equal to a Tier 1 job (shared Control-M server) is refused", r3.stderr)
    run4 = fixture(tmp / "d", mesh="acccheck")
    r4 = subprocess.run([sys.executable, str(SCRIPT), str(run4)], capture_output=True, text=True)
    j4 = load(run4)
    report(r4.returncode == 0 and sorted(j4) == ["BOX_ACCOUNTNG_GENERAL_NY_IRS", "GMBX1NY00D05", "GMBX3NY00D05"]
           and waits(j4, "BOX_ACCOUNTNG_GENERAL_NY_IRS") == ["GMBX3NY01D07-OK", "GMBX3NY02D07-OK"]
           and waits(j4, "GMBX1NY00D05") == ["GMBX1NY01D08-OK", "GMBX1NY02D08-OK"]
           and waits(j4, "GMBX3NY00D05") == ["GMBX3NY01D09-OK", "GMBX3NY02D09-OK"]
           and "GMBX7SPECD01" not in j4,
           "ACC check: ACC general (D07) and MTM (D09; depos D08) per product, from the ACC run; Madrid and the tactic "
           "scripts not copied", r4.stdout + r4.stderr)
    run5 = fixture(tmp / "e", over={"renames": {}})
    r5 = subprocess.run([sys.executable, str(SCRIPT), str(run5)], capture_output=True, text=True)
    run6 = fixture(tmp / "f", over={"controlm.CreatedBy": "<ask>"})
    r6 = subprocess.run([sys.executable, str(SCRIPT), str(run6)], capture_output=True, text=True)
    report(r5.returncode == 1 and "name-unmapped" in r5.stderr and "renames.GMBOX0113D02" in r5.stderr
           and r6.returncode == 1 and "controlm.CreatedBy" in r6.stderr,
           "refused: a legacy-named check of the reference branch without its target name (asked), CreatedBy missing",
           r5.stdout + r5.stderr + r6.stderr)
    (run / ".frozen").write_text("x")
    r7 = subprocess.run([sys.executable, str(SCRIPT), str(run)], capture_output=True, text=True)
    report(r7.returncode == 1 and "run-frozen" in r7.stderr, "a frozen run is refused", r7.stderr)
    print("\nall passed" if OK else "\nFAILURES")
    return 0 if OK else 1


if __name__ == "__main__":
    sys.exit(main())
