#!/usr/bin/env python3
"""
build_alm_jobs.py - skill box-alm-jobs: a new branch's ALM update jobs ("Update ALM values BOX", group 3015.65) and
its ALM flag job, copied from a reference branch's part of the Tier 1 ALM folder, once the branch's FE jobs are built
[operator, BOX experts, 2026-12-09 - "the same as Tier 1, adapted"].

    python3 scripts/build_alm_jobs.py runs/<BRANCH>/<tier>-<env>/alm-jobs/<name>_<YYYYMMDD>_<n>/
    python3 scripts/build_alm_jobs.py --scan <folder.json> [<folder.json> ...]     (alerts inventory only, any folder)

Reads <run>/alm-jobs-inputs.json, the FE run it names (target.fe_run: its fe-jobs-inputs.json and out/<FE folder>.json),
the reference ALM folder JSON (Tier 1: cib-boxfin-t1mdalmfields, Madrid ES + SLB LB) and the reference db.conf.
Never changes the FE run. Writes <run>/out/:

  <FOLDER>.json        the target's ALM SimpleFolder: one GMBX0<TT><bk>D10 per target book that has FE jobs (copied
                       from the reference template book's D10) + the flag job (the reference's GMBOX<RT>00D07, renamed)
  db.conf.proposal     one core-call line per D10 (the flag job is a dummy: no line); instrument = `dbconf.instrument`
                       (VACIO: "generic event for every instrument of a book" - BOX job expert, 2026-12-03)
  mapping.csv          target job <- reference job, book, waits, notes
  alerts.csv           every alert construct of the reference's jobs (If-actions: mail / notify / -NOK events ...;
                       job-level notifications; e-mail recipients) and what the target gets (all kept; recipients
                       mapped through `alerts.recipients`, else an OPEN placeholder)
  unix/                the Unix package (scripts/unix_package.py), as the FE agent's
  report.md            Tier 1's ALM jobs and alerts, what NY gets, the checks, what is OPEN

Rules (Tier 1 ALM folder, Devin read-only 2026-12-03):
  - D10 per book: waits the book's D06 of every product the book runs in the target's FE run (`waits`: all_products,
    default - the event is generic for a book's instruments; `template` = only the families the template waits for);
    emits its own -OK, G010014-..-OK, G010012-..-OK (the template's, renamed).
  - Flag job: a dummy waiting for every D10 and every per-book D04 of the target (as the reference flag waits its
    D10s and per-book D04s); its consumer in Tier 1 is GMBX0LCSAD02 "BOX Log Report Batch" (mdfinancialcheck) - not
    built here (open item, Juan).
  - Every wait must be a job of the target's FE run or of this folder; no reference token may remain.
Exit 0 written · 4 written with OPEN lines (recipients) · 1 refused · 2 bad invocation. Standard library only.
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
import build_fe_jobs as bfj  # noqa: E402  (read-only helpers: load_folder, events, branch_arg, Result ...)
import unix_package  # noqa: E402
from parse_job_confs import split_args  # noqa: E402

INPUTS = "alm-jobs-inputs.json"
OUT = "out"
STEP_RE = re.compile(r"^GMBX(\d{1,2})([A-Z]{2})(\d{2})D(\d{2})$")
D10_OLD_RE = re.compile(r"^GMBOX([A-Z]{2})(\d{2})D10$")
FLAG_OLD_RE = re.compile(r"^GMBOX([A-Z]{2})00D07$")
OPEN = "<OPEN"
ALERT_KEY_RE = re.compile(r"mail|notif|alert|shout|remedy|incident|critical", re.I)
ADDR_RE = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
RECIPIENT_KEYS = {"to", "cc", "bcc", "destination", "recipient", "recipients", "mailto"}
JOB_KEYS = ("Host", "FilePath", "RunAs", "Application", "SubApplication", "CreatedBy", "DocumentationFile",
            "DaysKeepActive", "Priority")


def get(d, path):
    for k in path.split("."):
        d = d.get(k) if isinstance(d, dict) else None
    return d


def undecided(v) -> bool:
    return bfj.undecided(v)


# --- alerts ---------------------------------------------------------------------------------------------------------

def alerts_of(job: str, node, path="") -> list[dict]:
    """Every alert construct of a job: actions inside If blocks (any Type but the job's own event bookkeeping is kept,
    -NOK Event:Add included) and job-level keys that look like a notification. Recipients = values of To/CC/... keys
    and every e-mail address found."""
    out = []

    def recips(n) -> list[str]:
        found = []

        def walk(x, key=""):
            if isinstance(x, dict):
                for k, v in x.items():
                    walk(v, k)
            elif isinstance(x, list):
                for v in x:
                    walk(v, key)
            elif isinstance(x, str):
                if key.lower() in RECIPIENT_KEYS:
                    found.extend(s.strip() for s in re.split(r"[;,]", x) if s.strip())
                else:
                    found.extend(m.group(0) for m in ADDR_RE.finditer(x))
        walk(n)
        return list(dict.fromkeys(found))

    def walk(n, p, in_if):
        if isinstance(n, dict):
            t = str(n.get("Type", ""))
            if in_if and t and not t.startswith("If"):
                out.append({"job": job, "path": p, "kind": t, "recipients": recips(n),
                            "subject": str(n.get("Subject", n.get("Message", "")) or "")})
                return
            for k, v in n.items():
                if k in ("eventsToWaitFor", "eventsToAdd", "eventsToDelete"):
                    continue
                kp = f"{p}.{k}" if p else k
                is_if = k.startswith("If") or str(v.get("Type", "") if isinstance(v, dict) else "").startswith("If")
                if not in_if and not is_if and ALERT_KEY_RE.search(k) and k not in ("Priority",):
                    out.append({"job": job, "path": kp, "kind": f"job key {k}", "recipients": recips(v),
                                "subject": "" if isinstance(v, (dict, list)) else str(v)})
                    continue
                walk(v, kp, in_if or is_if)
        elif isinstance(n, list):
            for i, v in enumerate(n):
                walk(v, f"{p}[{i}]", in_if)
    walk(node, path, False)
    return out


def scan(paths) -> int:
    rows = []
    for p in paths:
        name, _, jobs, _ = bfj.load_folder(Path(p))
        if name is None:
            print(f"{p}: no SimpleFolder", file=sys.stderr)
            return 2
        for j, o in jobs.items():
            rows += [{"folder": name, **a} for a in alerts_of(j, o)]
    print(f"# Alerts in {len(paths)} folder(s): {len(rows)}\n")
    print("| folder | job | kind | recipients | subject / value |\n|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['folder']} | {r['job']} | {r['kind']} | {', '.join(r['recipients']) or '-'} | {r['subject'][:80]} |")
    if not rows:
        print("| - | - | none found (no If-action, no notification key, no e-mail address) | - | - |")
    return 0


# --- inputs ---------------------------------------------------------------------------------------------------------

def books_of_register(path: Path) -> dict:
    """{book number: (label code, description)} from a books register (set-up-book-labels: code, description) or the
    branch's 00-books.csv (label_code_proposed, label_description)."""
    out = {}
    if not path or not path.exists():
        return out
    with path.open(newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            if (r.get("kind") or "book").strip().lower() not in ("book", ""):
                continue
            code = (r.get("code") or r.get("label_code_proposed") or "").strip()
            desc = (r.get("description") or r.get("label_description") or "").strip()
            m = re.fullmatch(r"X[A-Z]{2,3}(\d{2})", code)
            if m:
                out[m.group(1)] = (code, desc)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("run", nargs="?")
    ap.add_argument("--scan", nargs="+", help="Control-M folder JSONs: print their alerts and stop")
    a = ap.parse_args(argv)
    if a.scan:
        return scan(a.scan)
    if not a.run:
        ap.print_usage(sys.stderr)
        return 2
    folder = Path(a.run)
    if (folder / ".frozen").exists():
        print(f"REFUSED run-frozen: {folder} is frozen - a new attempt is a new run (scripts/new_run.py)", file=sys.stderr)
        return 1
    ip = folder / INPUTS
    if not ip.exists():
        print(f"REFUSED inputs-missing: {ip} (copy skills/box-alm-jobs/alm-jobs-inputs.example.json)", file=sys.stderr)
        return 2
    res = bfj.Result()
    rc = build(folder, json.loads(ip.read_text(encoding="utf-8-sig")), res)
    for code, where, msg in res.warns:
        print(f"  WARN {code}: {where} - {msg}")
    for code, where, msg in res.errors:
        print(f"  REFUSED {code}: {where} - {msg}", file=sys.stderr)
    return rc


def build(folder: Path, cfg: dict, res) -> int:  # noqa: C901 - one pass, in the order the files are written
    req = {"reference.alm_json": "the reference ALM folder JSON (cib-boxfin-t1mdalmfields/projects/...json)",
           "reference.token": "the reference branch's token in the ALM folder (SLB: LB)",
           "reference.template_book": "the reference book whose D10 is copied (SLB: 15)",
           "reference.flag_job": "the reference branch's ALM flag job (SLB: GMBOXLB00D07)",
           "reference.env_folder": "the reference job confs folder (runs/_reference/tier1-prod) - its db.conf",
           "target.fe_run": "the target's FE jobs run whose folder is merged (runs/<BRANCH>/<env>/fe-jobs/<run>)",
           "target.flag_job": "the target's ALM flag job (NY: GMBX0NY00D07)",
           "controlm.folder_name": "the target ALM folder (NY: JACD-T2USALMFIELDS-BOXFE-100068124)",
           "controlm.target_repo": "the target ALM repo (registry alm_controlm_repo; NY: cib-boxfin-t2usalmfields)",
           "controlm.CreatedBy": "the user ID of the person running the skill - asked every run [BOX team, 2026-10-26]"}
    for k, what in req.items():
        if undecided(get(cfg, k)):
            res.err("input-missing", f"{INPUTS}.{k}", what)
    if res.errors:
        return 1
    ref, tgt_in, cm_in = cfg["reference"], cfg.get("target") or {}, cfg["controlm"]
    fe_run = bfj.resolve(folder, tgt_in["fe_run"])
    fe_ip = fe_run / "fe-jobs-inputs.json"
    if not fe_ip.exists():
        res.err("fe-run-missing", f"{INPUTS}.target.fe_run", f"{fe_ip} - run the FE jobs first (box-fe-jobs-agent)")
        return 1
    fe = json.loads(fe_ip.read_text(encoding="utf-8-sig"))
    tgt = {**(fe.get("target") or {}), **{k: v for k, v in tgt_in.items() if not undecided(v)}}
    cm = {**(fe.get("controlm") or {}), **{k: v for k, v in cm_in.items() if not undecided(v)}}
    cm.pop("env", None)
    unix = {**(fe.get("unix") or {}), **{k: v for k, v in (cfg.get("unix") or {}).items() if not undecided(v)}}
    ttok, rtok = str(tgt["token"]).upper(), str(ref["token"]).upper()
    tb = str(ref["template_book"]).zfill(2)

    # --- the target's FE folder (books, D06 / D04) ------------------------------------------------------------------
    fe_json = fe_run / OUT / f"{(fe.get('controlm') or {}).get('folder_name', '')}.json"
    if not fe_json.exists():
        res.err("fe-folder-missing", str(fe_json), "the FE run's folder JSON (out/<FE folder>.json) is not there")
        return 1
    _, _, fe_jobs, _ = bfj.load_folder(fe_json)
    per_book = {}                                   # book -> {step: {family}}
    for j in fe_jobs:
        m = STEP_RE.match(j)
        if m and m.group(2) == ttok and m.group(3) != "00":
            per_book.setdefault(m.group(3), {}).setdefault(m.group(4), set()).add(m.group(1))
    want = {str(b).zfill(2) for b in bfj._as_list(tgt_in.get("books"))}
    books = sorted(b for b, s in per_book.items() if "06" in s and (not want or b in want))
    if want - set(books):
        res.err("book-without-fe", f"{INPUTS}.target.books", f"{', '.join(sorted(want - set(books)))}: no D06 in the FE run")
    if not books:
        res.err("no-books", str(fe_json), f"no GMBX<n>{ttok}<bk>D06 job in the FE folder")
        return 1
    reg = books_of_register(bfj.resolve(folder, tgt["books_register"]) if not undecided(tgt.get("books_register")) else None)
    if not reg and not undecided(tgt.get("books_register")):
        alt = bfj.resolve(folder, tgt["books_register"]).parent / "00-books.csv"
        reg = books_of_register(alt)

    # --- the reference ALM folder -----------------------------------------------------------------------------------
    rpath = bfj.resolve(folder, ref["alm_json"])
    if not rpath.exists():
        res.err("reference-missing", f"{INPUTS}.reference.alm_json", str(rpath))
        return 1
    rname, rheader, rjobs, rlines = bfj.load_folder(rpath)
    inv = {"new": [], "old": [], "flag": [], "other": [], "ended": []}
    for j, o in rjobs.items():
        m, mo, mf = STEP_RE.match(j), D10_OLD_RE.match(j), FLAG_OLD_RE.match(j)
        if m and m.group(2) == rtok and m.group(1) == "0" and m.group(4) == "10":
            inv["new"].append(j)
        elif mo and mo.group(1) == rtok:
            inv["old"].append(j)
        elif (mf and mf.group(1) == rtok) or j == ref["flag_job"]:
            inv["flag"].append(j)
        elif rtok in j:
            inv["other"].append(j)
        if (m and m.group(2) == rtok or mo and mo.group(1) == rtok or j == ref["flag_job"]) and o.get("EndDate"):
            inv["ended"].append(f"{j} (EndDate {o['EndDate']})")
    tmpl_name = f"GMBX0{rtok}{tb}D10"
    tmpl = rjobs.get(tmpl_name)
    if tmpl is None:
        res.err("template-missing", f"{INPUTS}.reference.template_book", f"{tmpl_name} is not in {rpath.name}")
    elif tmpl.get("EndDate"):
        res.err("template-ended", f"{INPUTS}.reference.template_book", f"{tmpl_name} has EndDate {tmpl['EndDate']} - "
                "choose an active book")
    rflag = rjobs.get(ref["flag_job"])
    if rflag is None:
        res.err("flag-missing", f"{INPUTS}.reference.flag_job", f"{ref['flag_job']} is not in {rpath.name}")
    if res.errors:
        return 1
    twaits = [it for it in (tmpl.get("eventsToWaitFor") or {}).get("Events", [])]
    if any(not isinstance(x, dict) for x in twaits):
        res.err("template-waits-complex", tmpl_name, "its waits use OR-groups - not the plain D06 list this skill copies")
        return 1
    tfams = set()
    for it in twaits:
        mm = STEP_RE.match(bfj.split_event(it["Event"])[1])
        if mm and mm.group(2) == rtok and mm.group(3) == tb and mm.group(4) == "06":
            tfams.add(mm.group(1))
        else:
            res.err("template-wait-unknown", tmpl_name, f"waits {it['Event']} - not a D06 of its book: decide with the "
                    "BOX job expert before copying")
    fwaits = [bfj.split_event(it.get("Event", ""))[1] for it in (rflag.get("eventsToWaitFor") or {}).get("Events", [])
              if isinstance(it, dict)]
    fclass = {"D10": 0, "per-book D04": 0, "old-named": 0, "other": 0}
    for w in fwaits:
        mm = STEP_RE.match(w)
        if mm and mm.group(4) == "10":
            fclass["D10"] += 1
        elif mm and mm.group(4) == "04" and mm.group(3) != "00":
            fclass["per-book D04"] += 1
        elif D10_OLD_RE.match(w) or re.match(r"^GMBOX\w+$", w):
            fclass["old-named"] += 1
        else:
            fclass["other"] += 1
            res.warn("flag-wait-other", ref["flag_job"], f"waits {w} - not copied (not a D10 or a per-book D04)")
    if res.errors:
        return 1

    # --- target values ----------------------------------------------------------------------------------------------
    mode = str(cfg.get("waits") or "all_products").strip().lower()
    if mode not in ("all_products", "template"):
        res.err("waits-bad", f"{INPUTS}.waits", f"{mode!r}: all_products or template")
        return 1
    rdisp, tdisp = str(ref.get("display") or ""), str(tgt.get("display") or ttok)
    recip_map = {str(k): str(v) for k, v in ((cfg.get("alerts") or {}).get("recipients") or {}).items()
                 if not str(k).startswith("_")}
    keep_alerts = str((cfg.get("alerts") or {}).get("keep") or "all").strip().lower()

    def adapt(o: dict, src: str, dst: str) -> dict:
        """A reference job as the target's: names, job-level values from the target's FE inputs, calendar."""
        s = json.dumps(o)
        s = s.replace(src, dst)
        n = json.loads(s)
        for k in JOB_KEYS:
            if k in cm and not undecided(cm[k]):
                n[k] = copy.deepcopy(cm[k])
        if isinstance(n.get("When"), dict) and "MonthDaysCalendar" in n["When"] and not undecided(cm.get("MonthDaysCalendar")):
            n["When"]["MonthDaysCalendar"] = cm["MonthDaysCalendar"]
        n.pop("EndDate", None)
        return n

    def disp(n: dict) -> dict:
        """The reference display in texts -> the target's (e.g. "Flag ALM values - SLB" -> "... - NY"); after the
        recipients are mapped, so an address is never rewritten."""
        if not (rdisp and tdisp):
            return n
        return json.loads(re.sub(r"\b" + re.escape(rdisp) + r"\b", tdisp, json.dumps(n)))

    alert_rows, opened = [], {}

    def adapt_alerts(job_ref: str, n: dict, job_tgt: str):
        """All alerts kept (BOX lead: assume all); recipients mapped, the reference display replaced in texts."""
        found = alerts_of(job_ref, rjobs[job_ref])
        if keep_alerts == "none":
            for a_ in found:
                alert_rows.append({**a_, "target_job": job_tgt, "target": "dropped (alerts.keep = none)"})
            return n
        s = json.dumps(n)
        for a_ in found:
            new = []
            for r in a_["recipients"]:
                t = recip_map.get(r)
                if undecided(t):
                    if r not in opened:
                        opened[r] = f"{OPEN}: {tgt.get('branch_code', ttok)} distribution list #{len(opened) + 1}>"
                        res.warn("alert-recipient-open", f"{INPUTS}.alerts.recipients.{r}", f"first in {job_tgt} "
                                 f"{a_['kind']}: the target's distribution list (the reference's teams must not "
                                 "receive the target's alerts)")
                    t = opened[r]
                s = s.replace(r, t)
                new.append(t)
            alert_rows.append({**a_, "target_job": job_tgt, "target": "kept; recipients: " + (", ".join(new) or "-")})
        return json.loads(s)

    # --- jobs -------------------------------------------------------------------------------------------------------
    jobs, mapping, d10s = {}, [], []
    tflag = str(tgt_in["flag_job"])
    prefix = str(tmpl.get("Description", "Update ALM values BOX")).rsplit(" - ", 1)[0]
    for b in books:
        t = f"GMBX0{ttok}{b}D10"
        fams = per_book[b]["06"] if mode == "all_products" else per_book[b]["06"] & tfams
        if not fams:
            res.err("book-no-wait", t, f"no D06 of the template's families ({', '.join(sorted(tfams))}) in book {b}")
            continue
        n = adapt(tmpl, tmpl_name, t)                   # FileName: the template's, renamed (its own job name)
        n["eventsToWaitFor"] = {"Type": "WaitForEvents",
                                "Events": [{"Event": f"GMBX{f}{ttok}{b}D06-OK"}
                                           for f in sorted(fams, key=lambda x: int(x))]}
        code, desc = reg.get(b, (f"X{ttok}{b}", ""))
        if not desc:
            res.warn("book-description-missing", b, f"no description in the books register - '{code}' used")
        n["Description"] = f"{prefix} - {desc or code}"
        n = disp(adapt_alerts(tmpl_name, n, t))
        jobs[t] = n
        d10s.append(t)
        added, dropped = sorted(fams - tfams, key=int), sorted(tfams - fams, key=int)
        mapping.append({"target_job": t, "reference_job": tmpl_name, "book": b, "label": code,
                        "waits": " ".join(f"GMBX{f}{ttok}{b}D06" for f in sorted(fams, key=int)),
                        "note": "; ".join(x for x in (
                            f"families not in the template's waits, added (the book runs them): {', '.join(added)}" if added else "",
                            f"template families the book does not run, dropped: {', '.join(dropped)}" if dropped else "") if x)})
    fl = adapt(rflag, ref["flag_job"], tflag)           # FileName kept as the reference's ("DUMMY" in Tier 1)
    d04 = [f"GMBX{f}{ttok}{b}D04" for b in sorted(per_book) for f in sorted(per_book[b].get("04", set()), key=int)]
    fwait = (d10s if fclass["D10"] else []) + (d04 if fclass["per-book D04"] else [])
    fl["eventsToWaitFor"] = {"Type": "WaitForEvents", "Events": [{"Event": f"{w}-OK"} for w in fwait]}
    fl = disp(adapt_alerts(ref["flag_job"], fl, tflag))
    jobs[tflag] = fl
    mapping.append({"target_job": tflag, "reference_job": ref["flag_job"], "book": "branch", "label": "",
                    "waits": f"{len(d10s)} D10 + {len(d04) if fclass['per-book D04'] else 0} per-book D04",
                    "note": f"dummy flag; reference waits {fclass['D10']} D10, {fclass['per-book D04']} per-book D04, "
                            f"{fclass['old-named']} old-named (not copied), {fclass['other']} other"})
    if res.errors:
        return 1

    # --- checks -----------------------------------------------------------------------------------------------------
    known = set(fe_jobs) | set(jobs)
    for t, o in jobs.items():
        for it in bfj.event_items(o.get("eventsToWaitFor", {})):
            if bfj.split_event(it["Event"])[1] not in known:
                res.err("wait-unknown", t, f"waits {it['Event']} - no such job in the FE run or this folder")
    names = set(rjobs)
    leftover = re.compile(r"GMBX\d{1,2}" + rtok + r"\d\d|GMBOX" + rtok + r"\d\d|X" + rtok + r"\d\d|"
                          + (r"\b" + re.escape(rdisp) + r"\b" if rdisp else r"(?!)"))
    for t, o in jobs.items():
        hit = leftover.search(json.dumps(o))
        if hit:
            res.err("reference-leftover", t, f"still holds {hit.group(0)!r} from the reference")
        if t in names:
            res.err("name-clash", t, "the target job has a reference job's name")
    if res.errors:
        return 1

    # --- db.conf ----------------------------------------------------------------------------------------------------
    dbp = bfj.resolve(folder, ref["env_folder"]) / "db.conf"
    dbl = dbp.read_text(encoding="utf-8", errors="replace").splitlines() if dbp.exists() else []
    src = next((x.strip() for x in dbl if x.strip().startswith(tmpl_name + ":")), None)
    conf, group = [], ""
    if src is None:
        res.err("dbconf-template-missing", str(dbp), f"no db.conf line for {tmpl_name}")
        return 1
    mline = re.match(r"^([^:]+):([^:]*):([^:]*):(.*)$", src)
    cm_ = re.search(r"((?:[A-Za-z_][\w$#]*\.){1,2})(f_executegroup)\s*\(", mline.group(4), re.I) if mline else None
    if not cm_:
        res.err("dbconf-template-unreadable", f"{dbp.name}", src[:120])
        return 1
    args = split_args(mline.group(4)[cm_.end():])
    args += ["NULL"] * (7 - len(args))
    group, _, dt, _, rmode, rlab, rsub = args[:7]
    if not undecided(tgt.get("local_group_suffix")) and group.endswith(str(tgt["local_group_suffix"])):
        res.err("local-group", tmpl_name, f"group {group} is local to the reference installation")
        return 1
    if not bfj.LABEL_RE.search(rlab):
        res.err("dbconf-template-no-label", tmpl_name, f"its db.conf line passes no f_getPKByLabel: {src[:120]}")
        return 1
    fmt = str(tgt.get("dbconf_format") or "wrapper").strip().lower()
    vals = {k.upper(): str(v) for k, v in (tgt.get("constant_values") or {}).items() if not k.startswith("_")}
    instr = str(get(cfg, "dbconf.instrument") or "VACIO").strip().upper()
    for t in d10s:
        code = reg.get(t[-5:-3], (f"X{ttok}{t[-5:-3]}", ""))[0]
        lab = bfj.LABEL_RE.sub(f"f_getPKByLabel('{code}')", rlab).strip()
        if fmt == "pgt_prg":
            mc = re.search(r"\b(CST_[A-Z0-9_]+)\s*$", rmode, re.I)
            vst = vals.get(mc.group(1).upper(), rmode) if mc else rmode
            ins = "NULL" if instr == "VACIO" else instr
            sub = "NULL" if re.search(r"CST_PK_VACIO|^NULL$", rsub.strip(), re.I) else rsub
            core = tgt.get("core_call") or "PGT_PRG.Pkg_BatchProcess.p_ExecuteGroup"
            ctime = tgt.get("core_time") or bfj.TIME_ARG
            conf.append(f"{t}:T:P:{core}({group}, {bfj.branch_arg(tgt)}, {dt}, {ins}, {ctime}, {vst}, {lab}, {sub});")
        else:
            if str(tgt.get("wrapper_args")) == "5":
                res.err("wrapper-no-label", f"{INPUTS}.target.dbconf_format", "the target wrapper takes no label - "
                        "use dbconf_format pgt_prg (as the FE run)")
                return 1
            own = f"{tgt['wrapper_owner']}.PKG_GMBATCHPROCESS"
            ins = f"{own}.CST_PK_VACIO" if instr == "VACIO" else instr
            md = re.sub(r"^.*\.(CST_\w+)$", own + r".\1", rmode.strip())
            conf.append(f"{t}:{mline.group(2)}:{mline.group(3)}:{tgt['wrapper_owner']}.Pkg_GMBatchprocess.f_ExecuteGroup("
                        f"{group}, {own}.{tgt['branch_const']}, {dt}, {ins}, {md}, {lab}, {rsub})")
    if any(x.strip().startswith(ref["flag_job"] + ":") for x in dbl):
        res.warn("flag-has-dbconf", ref["flag_job"], "the reference flag has a db.conf line - the target flag is built "
                 "as a dummy without one; check with the BOX job expert")
    bad = bfj.dbconf_colon(conf)
    if bad:
        res.err("dbconf-colon", f"{INPUTS}.target.core_time", f"{', '.join(bad)}: a ':' inside the call")
        return 1

    # --- write ------------------------------------------------------------------------------------------------------
    od = folder / OUT
    if od.exists():
        import shutil
        shutil.rmtree(od)
    od.mkdir(parents=True)
    header = {}
    for k, v in rheader.items():
        header[k] = cm.get(k, v) if not undecided(cm.get(k)) else v
    header["Type"] = rheader.get("Type", "SimpleFolder")
    fname = cm["folder_name"]
    (od / f"{fname}.json").write_text(json.dumps({fname: {**header, **jobs}}, indent=2, ensure_ascii=False) + "\n",
                                      encoding="utf-8", newline="\n")
    banner = f"# ALM - Update ALM values BOX ({tgt.get('branch_code', ttok)}), group {group}, built by build_alm_jobs.py"
    (od / "db.conf.proposal").write_text("\n".join([banner] + conf) + "\n", encoding="utf-8", newline="\n")
    with (od / "mapping.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["target_job", "reference_job", "book", "label", "waits", "note"])
        w.writeheader()
        w.writerows(mapping)
    with (od / "alerts.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["job", "path", "kind", "recipients", "subject", "target_job", "target"])
        w.writeheader()
        for r in alert_rows:
            w.writerow({**r, "recipients": " ".join(r["recipients"])})
    ref_all = alerts_of_folder(rjobs, rtok, ref["flag_job"])
    upk = unix_package.write(od / "unix", od / "db.conf.proposal", None,
                             str(unix.get("scripts_dir") or cm.get("FilePath")),
                             None if undecided(unix.get("templates_dir")) else str(unix["templates_dir"]),
                             None if undecided(unix.get("etc_dir")) else str(unix["etc_dir"]),
                             bfj.resolve(folder, unix["reference_unix_dir"]) if not undecided(unix.get("reference_unix_dir"))
                             else bfj.resolve(folder, ref["env_folder"]) / "unix",
                             str(unix.get("reference_etc_dir") or "/appl/gm/etc"))
    have = {str(x) for x in (unix.get("existing_scripts") or []) if not undecided(x)}
    missing = [m for m in upk["missing"] if m not in have]
    for m in missing:
        res.warn("unix-script-missing", m, "not in the reference unix folder - the BOX team provides it")
    opens = sorted(opened)
    rep = [f"# ALM jobs - {tgt.get('branch_code', ttok)} ({fname})", "",
           f"Built from the reference {rdisp or rtok} part of `{rname}` (`{rpath.name}`), template book {tb} "
           f"(`{tmpl_name}`), and the FE run `{tgt_in['fe_run']}`. Target repo: `{cm['target_repo']}`.", "",
           "## Tier 1 (reference) - what exists", "",
           f"| | {rtok} |", "|---|---|",
           f"| per-book D10, new names (`GMBX0{rtok}<bk>D10`) | {len(inv['new'])} |",
           f"| per-book D10, old names (`GMBOX{rtok}<bk>D10`) | {len(inv['old'])} |",
           f"| flag job | {', '.join(inv['flag']) or '-'} |",
           f"| ended | {', '.join(inv['ended']) or 'none'} |",
           f"| other jobs with the token | {', '.join(inv['other']) or 'none'} |", "",
           f"Flag `{ref['flag_job']}` waits: " + ", ".join(f"{k} {v}" for k, v in fclass.items()) + ". In Tier 1 it is "
           "waited for by `GMBX0LCSAD02` \"BOX Log Report Batch\" (mdfinancialcheck) - **not built here**: whether the "
           "target wants the LCSA report jobs is an open item (Juan).", "",
           "## Alerts", "",
           "**a. In Tier 1** (every alert construct of the reference's ALM jobs - If-actions, notification keys, "
           "e-mail recipients):", ""]
    if ref_all:
        rep += ["| job | kind | recipients | subject / value |", "|---|---|---|---|"]
        rep += [f"| {r['job']} | {r['kind']} | {', '.join(r['recipients']) or '-'} | {r['subject'][:60]} |" for r in ref_all]
    else:
        rep += ["- **none** in the reference's ALM jobs (no If-action, no notification key, no e-mail address). The "
                "Tier 1 follow-up of the batch is the check meshes and the BPM report CSA uses (BOX job expert, "
                "2026-12-03) - open item with Juan."]
    rep += ["", f"**b. For {tgt.get('branch_code', ttok)}:** " + ("all kept (BOX lead: assume all)." if keep_alerts != "none"
            else "none (alerts.keep = none)."),
            f"**c. Recipients:** " + (f"**{len(opens)} OPEN** ({', '.join(opens)}) - give `alerts.recipients` (reference "
                                      "recipient -> the target's distribution list), then run again." if opens else
                                      ("mapped through `alerts.recipients`." if alert_rows else "no recipient to map.")),
            "", f"## {tgt.get('branch_code', ttok)} - what is built", "",
            f"- **{len(d10s)} D10 jobs** (books {', '.join(books)}), waits: "
            + ("the book's D06 of **every product it runs** (`waits: all_products`)" if mode == "all_products"
               else f"the template's families ({', '.join(sorted(tfams, key=int))})"),
            f"- **Flag `{tflag}`** (dummy): waits {len(fwait)} events ({len(d10s)} D10"
            + (f" + {len(d04)} per-book D04" if fclass["per-book D04"] else "") + ")",
            f"- **db.conf**: {len(conf)} line(s), group `{group}`, instrument "
            + ("`NULL` (VACIO - generic event for a book's instruments, BOX job expert 2026-12-03)" if instr == "VACIO"
               else f"`{instr}`") + f", format `{fmt}`",
            f"- **Unix package**: `unix/` ({upk['db']} db.conf job(s))"
            + (f"; missing scripts: {', '.join(missing)}" if missing else ""),
            f"- Job values from the FE run's inputs: Host `{cm.get('Host')}`, FilePath `{cm.get('FilePath')}`, RunAs "
            f"`{cm.get('RunAs')}`, calendar `{cm.get('MonthDaysCalendar')}`, CreatedBy `{cm.get('CreatedBy')}`", "",
            "## Checks", "",
            "- every wait is a job of the FE run or of this folder ✅",
            f"- no `{rtok}` job, label or `{rdisp}` text left ✅", "",
            "## Still to do (outside this skill)", "",
            f"- PR: `python3 scripts/stage_target_pr.py {folder}` -> `{cm['target_repo']}` (after the operator's yes)",
            "- Descriptors `pre.json` / `pro.json` in `cib-auki-aukicnfgsrvc/" + cm["target_repo"] + "/` by hand, with "
            "the FE folder's per-environment values (Host, ControlmServer, OrderMethod)",
            "- Deploy `unix/` (db.conf lines + one script per D10) - the BOX team",
            "- Open items (Juan): LCSA report jobs for the branch; FINANCIALCHECK / ACCCHECK meshes (FDH, BPM report)"]
    (od / "report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    print(f"  wrote {od}: {len(d10s)} D10 + flag, {len(conf)} db.conf line(s), {len(alert_rows)} alert(s)"
          + (f", {len(opens)} OPEN recipient(s)" if opens else ""))
    return 4 if opens else 0


def alerts_of_folder(rjobs: dict, rtok: str, flag: str) -> list[dict]:
    out = []
    for j, o in rjobs.items():
        m, mo = STEP_RE.match(j), D10_OLD_RE.match(j)
        if (m and m.group(2) == rtok) or (mo and mo.group(1) == rtok) or j == flag:
            out += alerts_of(j, o)
    return out


if __name__ == "__main__":
    sys.exit(main())
