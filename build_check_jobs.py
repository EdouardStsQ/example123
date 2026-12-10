#!/usr/bin/env python3
"""
build_check_jobs.py - skill box-check-jobs: a new branch's check meshes - the financial check folder (Tier 1
cib-boxfin-mdfinancialcheck: one "BOX FINANCIAL CHECK - <branch> - <product>" barrier per product, and the CSA log
report jobs) or the ACC check folder (cib-boxacc-t1mdacccheck: "BOX_ACCOUNTNG_GENERAL_<branch>_<PROD>" and the MTM
barrier per product) - copied from the reference branch's jobs, once the branch's FE / ACC / ALM jobs are built
[operator, BOX lead, BOX experts, 2026-12-10].

    python3 scripts/build_check_jobs.py runs/<BRANCH>/<tier>-<env>/check-jobs/<name>_<YYYYMMDD>_<n>/

Reads <run>/check-jobs-inputs.json and the target's runs it names (sources.fe_run / acc_run / alm_run: their
out/<folder>.json, read only). Writes <run>/out/: <FOLDER>.json, mapping.csv, reports-shell.proposal (the CSA report
jobs' Unix registration lines, when built), report.md (what Tier 1 has, what the branch gets, every question still
open - the same list each run, so nothing is decided in a chat).

Rules (Devin read-only 2026-12-10; Confluence "CSA Logs" via a BOX expert 2026-12-10):
  - A reference barrier (dummy) of the reference branch waits the same step of every book of a product
    (GMBX<p><RT><bk>D<ss>, old-named books ignored): the target's barrier waits that step of every target book of the
    product, from the target's runs; a product the target does not run -> the barrier is not built (listed).
  - Name: `renames` first (the legacy GMBOX... names), else the reference token / branch display swapped
    (GMBX3LB00D04 -> GMBX3NY00D04; BOX_ACCOUNTNG_GENERAL_SLB_IRS -> ..._NY_IRS). Emits renamed alike (-OK, G010014-,
    G010012- - the global events the BPM report / FDH follow).
  - CSA log reports (financial check only): built only once `csa_reports.names` gives the target's job names (the DEV
    Control-M server is shared with Tier 1: GMBX0LCSAD02-OK would clash); the batch one waits the target's ALM flag(s).
    Their scripts are a Unix port (Tier 2 Unix repo) - see docs/reference/csa-log-reports.md.
  - Every wait is a job of the target's runs or of this folder; no target name is a reference / Tier 1 name; no
    reference token or display left.
Exit 0 written · 4 written with OPEN items · 1 refused · 2 bad invocation. Standard library only.
"""
from __future__ import annotations

import argparse
import copy
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_fe_jobs as bfj  # noqa: E402  (read-only helpers)

INPUTS = "check-jobs-inputs.json"
OUT = "out"
STEP_RE = re.compile(r"^GMBX(\d{1,2})([A-Z]{2})(\d{2})D(\d{2})$")
JOB_KEYS = ("Host", "FilePath", "RunAs", "Application", "CreatedBy", "DocumentationFile")
CSA_DEFAULT = {"GMBX0LCSAD01": "online", "GMBX0LCSAD02": "batch", "GMBX0STADD01": "statistics"}


def undecided(v) -> bool:
    return bfj.undecided(v)


def get(d, path):
    for k in path.split("."):
        d = d.get(k) if isinstance(d, dict) else None
    return d


def folder_jobs(p: Path) -> dict:
    _, _, jobs, _ = bfj.load_folder(p)
    return jobs


def run_jobs(folder: Path, run: str, res) -> dict:
    """The jobs of every folder JSON in a run's out/ (FE, ACC or ALM)."""
    d = bfj.resolve(folder, run) / OUT
    if not d.is_dir():
        res.err("source-run-missing", run, f"{d} - build that run first")
        return {}
    out = {}
    for p in sorted(d.glob("*.json")):
        try:
            out.update(folder_jobs(p))
        except (json.JSONDecodeError, StopIteration):
            continue
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("run")
    a = ap.parse_args(argv)
    folder = Path(a.run)
    if (folder / ".frozen").exists():
        print(f"REFUSED run-frozen: {folder} is frozen - a new attempt is a new run (scripts/new_run.py)", file=sys.stderr)
        return 1
    ip = folder / INPUTS
    if not ip.exists():
        print(f"REFUSED inputs-missing: {ip} (copy skills/box-check-jobs/check-jobs-inputs.example.json)", file=sys.stderr)
        return 2
    res = bfj.Result()
    rc = build(folder, json.loads(ip.read_text(encoding="utf-8-sig")), res)
    for code, where, msg in res.warns:
        print(f"  WARN {code}: {where} - {msg}")
    for code, where, msg in res.errors:
        print(f"  REFUSED {code}: {where} - {msg}", file=sys.stderr)
    return rc


def build(folder: Path, cfg: dict, res) -> int:  # noqa: C901 - one pass, in the order the files are written
    req = {"mesh": "financialcheck or acccheck",
           "reference.folder_json": "the reference check folder JSON (cib-boxfin-mdfinancialcheck / "
                                    "cib-boxacc-t1mdacccheck projects/...json)",
           "reference.token": "the reference branch's token (SLB: LB)",
           "reference.display": "the reference branch in names and descriptions (SLB: SLB)",
           "target.token": "the target's token (NY)", "target.display": "the target in names and descriptions (NY)",
           "sources.fe_run": "the target's FE jobs run (merged) - its out/ folder JSON",
           "controlm.folder_name": "the target check folder", "controlm.target_repo": "the target check repo",
           "controlm.CreatedBy": "the user ID of the person running the skill - asked every run [BOX team, 2026-10-26]"}
    for k, what in req.items():
        if undecided(get(cfg, k)):
            res.err("input-missing", f"{INPUTS}.{k}", what)
    mesh = str(cfg.get("mesh") or "").strip().lower()
    if mesh and mesh not in ("financialcheck", "acccheck"):
        res.err("mesh-bad", f"{INPUTS}.mesh", f"{mesh!r}: financialcheck or acccheck")
    if mesh == "acccheck" and undecided(get(cfg, "sources.acc_run")):
        res.err("input-missing", f"{INPUTS}.sources.acc_run", "the target's ACC jobs run - the ACC check waits its jobs")
    if res.errors:
        return 1
    ref, tgt, cm_in = cfg["reference"], cfg["target"], cfg["controlm"]
    rtok, ttok = str(ref["token"]).upper(), str(tgt["token"]).upper()
    rdisp, tdisp = str(ref["display"]), str(tgt["display"])
    fe_run = bfj.resolve(folder, cfg["sources"]["fe_run"])
    fe_in = json.loads((fe_run / "fe-jobs-inputs.json").read_text(encoding="utf-8-sig")) \
        if (fe_run / "fe-jobs-inputs.json").exists() else {}
    cm = {**(fe_in.get("controlm") or {}), **{k: v for k, v in cm_in.items() if not undecided(v)}}
    cm.pop("env", None)
    tjobs = {}
    for k in ("fe_run", "acc_run", "alm_run"):
        if not undecided(get(cfg, f"sources.{k}")):
            tjobs.update(run_jobs(folder, cfg["sources"][k], res))
    if res.errors:
        return 1
    rpath = bfj.resolve(folder, ref["folder_json"])
    if not rpath.exists():
        res.err("reference-missing", f"{INPUTS}.reference.folder_json", str(rpath))
        return 1
    rname, rheader, rjobs, _ = bfj.load_folder(rpath)
    renames = {k: v for k, v in (cfg.get("renames") or {}).items() if not str(k).startswith("_")}
    csa = cfg.get("csa_reports") or {}
    csa_names = {k: v for k, v in (csa.get("names") or {}).items() if not str(k).startswith("_")}
    opens, dropped, mapping, jobs = [], [], [], {}

    def of_ref_branch(j: str, o: dict) -> bool:
        m = STEP_RE.match(j)
        return bool(m and m.group(2) == rtok) or f"_{rdisp.upper()}_" in j.upper() or j in renames \
            or f"- {rdisp} -" in str(o.get("Description", ""))

    def target_name(j: str):
        if j in renames:
            return None if undecided(renames[j]) else str(renames[j])
        m = STEP_RE.match(j)
        if m and m.group(2) == rtok:
            return f"GMBX{m.group(1)}{ttok}{m.group(3)}D{m.group(4)}"
        if f"_{rdisp.upper()}_" in j.upper():
            return re.sub(f"_{re.escape(rdisp)}_", f"_{tdisp}_", j, flags=re.I)
        return None

    def adapt(o: dict, src: str, dst: str) -> dict:
        n = json.loads(json.dumps(o).replace(src, dst))
        for k in JOB_KEYS:
            if k in n and not undecided(cm.get(k)):
                n[k] = copy.deepcopy(cm[k])
        if isinstance(n.get("When"), dict) and "MonthDaysCalendar" in n["When"] and not undecided(cm.get("MonthDaysCalendar")):
            n["When"]["MonthDaysCalendar"] = cm["MonthDaysCalendar"]
        if n.get("FileName") == src:
            n["FileName"] = dst
        n.pop("EndDate", None)
        return json.loads(re.sub(r"\b" + re.escape(rdisp) + r"\b", tdisp, json.dumps(n)))

    # --- barriers ---------------------------------------------------------------------------------------------------
    tier1 = set(rjobs)
    for j, o in rjobs.items():
        if j in CSA_DEFAULT or not of_ref_branch(j, o):
            continue
        waits = [bfj.split_event(it["Event"])[1] for it in bfj.event_items(o.get("eventsToWaitFor", {}))]
        pats, legacy, other = set(), 0, []
        for w in waits:
            m = STEP_RE.match(w)
            if m and m.group(2) == rtok and m.group(3) != "00":
                pats.add((m.group(1), m.group(4)))
            elif re.match(r"^GMBOX\w+$", w):
                legacy += 1
            else:
                other.append(w)
        if other:
            res.err("reference-wait-unknown", j, f"waits {', '.join(other[:4])} - not a per-book step of its branch: ask "
                    "the BOX job expert before copying")
            continue
        t = target_name(j)
        if t is None:
            res.err("name-unmapped", f"{INPUTS}.renames.{j}", f"the target's name for {j} ({o.get('Description', '')})")
            continue
        tw = sorted({x for x in tjobs for (p, ss) in pats
                     if (m := STEP_RE.match(x)) and m.group(1) == p and m.group(2) == ttok and m.group(3) != "00"
                     and m.group(4) == ss}, key=lambda x: (STEP_RE.match(x).group(3), int(STEP_RE.match(x).group(1))))
        if not tw:
            dropped.append((j, t, "the target runs none of its products' steps " + ", ".join(f"GMBX{p}..D{s}" for p, s in sorted(pats))))
            continue
        n = adapt(o, j, t)
        n["eventsToWaitFor"] = {"Type": "WaitForEvents", "Events": [{"Event": f"{x}-OK"} for x in tw]}
        jobs[t] = n
        mapping.append({"target_job": t, "reference_job": j, "kind": "barrier" if o.get("RunAsDummy") else "script",
                        "waits": f"{len(tw)} x " + ", ".join(sorted({f'GMBX{p}{ttok}<bk>D{s}' for p, s in pats})),
                        "note": f"{legacy} old-named waits of the reference not copied" if legacy else ""})

    # --- CSA log reports (financial check) --------------------------------------------------------------------------
    shell = []
    if mesh == "financialcheck":
        flags = [str(x) for x in bfj._as_list(csa.get("batch_waits"))]
        for rj, kind in CSA_DEFAULT.items():
            if rj not in rjobs:
                continue
            nm = csa_names.get(rj)
            if isinstance(nm, str) and nm.strip().upper() == "SKIP":
                dropped.append((rj, "-", "csa_reports.names: SKIP"))
                continue
            if undecided(nm):
                opens.append(f"`csa_reports.names.{rj}`: the target's name for the CSA {kind} job ({rjobs[rj].get('Description')}) "
                             "- not built until given (the DEV Control-M server is shared with Tier 1)")
                continue
            o = rjobs[rj]
            n = adapt(o, rj, str(nm))
            if kind == "batch":
                miss = [f for f in flags if f not in tjobs]
                if not flags or miss:
                    res.err("csa-batch-waits", f"{INPUTS}.csa_reports.batch_waits", "the target's ALM flag job(s) the batch "
                            f"report waits for, built in sources.alm_run ({', '.join(miss) or 'none given'})")
                    continue
                n["eventsToWaitFor"] = {"Type": "WaitForEvents", "Events": [{"Event": f"{f}-OK"} for f in flags]}
            if kind == "online":
                times = csa.get("online_times")
                if undecided(times):
                    opens.append("`csa_reports.online_times`: the online report's run times for the target (Tier 1: "
                                 f"{', '.join(get(o, 'RerunSpecificTimes.At') or []) or 'as the reference'}) - the reference's kept")
                elif isinstance(n.get("RerunSpecificTimes"), dict):
                    n["RerunSpecificTimes"]["At"] = [str(x) for x in times]
            jobs[str(nm)] = n
            script = str(o.get("FileName") or "")
            shell.append(f"{nm}:Y:bin:{script} $ODATE" if script and script != "DUMMY" else f"# {nm}: no script")
            mapping.append({"target_job": str(nm), "reference_job": rj, "kind": f"CSA {kind} report",
                            "waits": ", ".join(f"{f}-OK" for f in flags) if kind == "batch" else "-",
                            "note": f"script {script} - NY's copy in the Tier 2 Unix repo (csa-log-reports.md)"})
    # every question of the CSA port, asked each run until answered (BOX lead / job expert)
    for k, what in (("recipients", "the target's CSA distribution list (a shared mailbox preferred) - Tier 1's are inside the .ksh"),
                    ("smtp_relay", "the mail relay of the target's Unix user (Tier 1: STMP_RELAY / USER_RELAY / PASS_RELAY / MANT_MADRID)"),
                    ("calendar_pk", "the previous-working-day calendar of the batch report's FX option check (Tier 1 84.4 TARGET)"),
                    ("fx_option_check", "keep / filter / drop the 'FX OPTION Missing in BOX_FE' check while the target's BOX FX is not live")):
        if mesh == "financialcheck" and undecided(csa.get(k)):
            opens.append(f"`csa_reports.{k}`: {what}")
    if mesh == "financialcheck" and undecided(csa.get("bpm_owner")):
        opens.append("`csa_reports.bpm_owner`: who registers the target's check events (G010014- / G010012-) in the "
                     "BPM report / FDH and who follows them - not in any repo (BOX lead)")

    # --- checks -----------------------------------------------------------------------------------------------------
    known = set(tjobs) | set(jobs)
    for t, o in jobs.items():
        for it in bfj.event_items(o.get("eventsToWaitFor", {})):
            if bfj.split_event(it["Event"])[1] not in known:
                res.err("wait-unknown", t, f"waits {it['Event']} - no such job in the target's runs or this folder")
        if t in tier1:
            res.err("name-clash", t, "a Tier 1 job of the reference folder has this name - its events would clash on a "
                    "shared Control-M server")
        if t in tjobs:
            res.err("name-clash", t, "already a job of the target's FE / ACC / ALM runs")
    left = re.compile(r"GMBX\d{1,2}" + rtok + r"\d\d|GMBOX" + rtok + r"\d\d|\b" + re.escape(rdisp) + r"\b")
    for t, o in jobs.items():
        h = left.search(json.dumps(o))
        if h:
            res.err("reference-leftover", t, f"still holds {h.group(0)!r}")
    if res.errors:
        return 1
    if not jobs:
        res.err("nothing-built", rname, "no job of the reference branch could be built for the target")
        return 1

    # --- write ------------------------------------------------------------------------------------------------------
    od = folder / OUT
    if od.exists():
        import shutil
        shutil.rmtree(od)
    od.mkdir(parents=True)
    header = {k: (cm.get(k) if not undecided(cm.get(k)) else v) for k, v in rheader.items()}
    header["Type"] = rheader.get("Type", "SimpleFolder")
    fname = cm["folder_name"]
    (od / f"{fname}.json").write_text(json.dumps({fname: {**header, **jobs}}, indent=2, ensure_ascii=False) + "\n",
                                      encoding="utf-8", newline="\n")
    with (od / "mapping.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["target_job", "reference_job", "kind", "waits", "note"])
        w.writeheader()
        w.writerows(mapping)
    if shell:
        (od / "reports-shell.proposal").write_text(
            "# CSA log reports - the target's registration lines (Tier 1: src/appl/gm/etc/Reports_BOX_Shell.txt)\n"
            + "\n".join(shell) + "\n", encoding="utf-8", newline="\n")
    rb = [j for j in rjobs if of_ref_branch(j, rjobs[j]) and j not in CSA_DEFAULT]
    rep = [f"# {mesh} - {tgt.get('branch_code', ttok)} ({fname})", "",
           f"From the reference {rdisp} part of `{rname}` and the target's runs "
           + ", ".join(f"`{cfg['sources'][k]}`" for k in ("fe_run", "acc_run", "alm_run") if not undecided(get(cfg, f"sources.{k}")))
           + f". Target repo: `{cm['target_repo']}`.", "",
           "## Tier 1 (reference)", "",
           f"- {len(rjobs)} jobs; the reference branch's: {len(rb)} ({', '.join(sorted(rb))})",
           f"- shared jobs: {', '.join(j for j in CSA_DEFAULT if j in rjobs) or 'none'}", "",
           f"## {tgt.get('branch_code', ttok)} - built", "",
           "| target job | from | kind | waits | note |", "|---|---|---|---|---|"]
    rep += [f"| {m['target_job']} | {m['reference_job']} | {m['kind']} | {m['waits']} | {m['note']} |" for m in mapping]
    if dropped:
        rep += ["", "Not built:", ""] + [f"- `{a}` → `{b}`: {c}" for a, b, c in dropped]
    rep += ["", "## Open questions (asked every run until answered in the inputs)", ""]
    rep += [f"- {x}" for x in opens] or ["- none"]
    rep += ["", "## Checks", "", "- every wait is a job of the target's runs or of this folder ✅",
            "- no target name is a Tier 1 or target job name ✅", f"- no `{rtok}` / `{rdisp}` left ✅", "",
            "## Outside this skill", "",
            f"- PR: `python3 scripts/stage_target_pr.py {folder}` → `{cm['target_repo']}` (after the operator's yes)",
            f"- Descriptors `pre.json` / `pro.json` in `cib-auki-aukicnfgsrvc/{cm['target_repo']}/` by hand"]
    if mesh == "financialcheck":
        rep += ["- CSA report scripts (2 `.ksh` + 2 `.sql` + `permisos_ficheros.ksh`) and `reports-shell.proposal`: the "
                "Unix port in the Tier 2 Unix repo - `docs/reference/csa-log-reports.md`"]
    (od / "report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    print(f"  wrote {od}: {len(jobs)} job(s), {len(dropped)} not built, {len(opens)} open question(s)")
    return 4 if opens else 0


if __name__ == "__main__":
    sys.exit(main())
