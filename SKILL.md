---
name: box-alm-jobs
description: Builds a new branch's ALM update jobs (Control-M folder ALMFIELDS - one "Update ALM values BOX" D10 per book and the branch's ALM flag job) from the reference branch's part of the Tier 1 ALM folder, with Tier 1's alerts inventoried and kept, once the branch's FE jobs are built. Use after box-fe-jobs-agent, before the branch's batch is tested end to end.
---

# Build a branch's ALM jobs

`[operator, BOX experts, BOX lead, 2026-12-09]` NY's ALM jobs were never built: they live in their own Control-M folder
(Tier 1 `JACD-T1MDALMFIELDS-BOXFE-100068124`, repo `cib-boxfin-t1mdalmfields`, Madrid ES + SLB LB), which neither
`box-fe-jobs-agent` nor `box-acc-jobs-agent` reads. **A separate skill, run after the FE jobs**, so the FE workflow is
not touched: it only reads the FE run (never writes it). "The same as Tier 1, adapted" (BOX experts).

**Script:** `scripts/build_alm_jobs.py` (standard library; read-only helpers from `build_fe_jobs.py`, the Unix
package of `unix_package.py`). Tests: `scripts/tests/test_build_alm_jobs.py`.

## What Tier 1 has (Devin, read-only, 2026-12-03)

| | Madrid (ES) | SLB (LB) |
|---|---|---|
| per-book D10, group `3015.65` "Update ALM values BOX" (event `4057.65`), from `db.conf` | 15 old-named + 41 new | 12 old-named + 4 new (`GMBX0LB13/14/15/99D10`; 99 ended) |
| flag job (dummy, priority very low) waiting every D10 and per-book D04 | `GMBOXES00D07` | `GMBOXLB00D07` |
| who waits for the flag | `GMBX0LCSAD02` "BOX Log Report Batch" (`cib-boxfin-mdfinancialcheck`) | same |

## The rules

| Rule | Source |
|---|---|
| One `GMBX0<TT><bk>D10` per target book with FE jobs, copied from the reference template book's D10 (SLB 15) | BOX experts, 2026-12-09 |
| D10 waits the book's D06 of **every product the book runs** in the FE run (`waits: all_products`; `template` = the template's families only) | BOX job expert, 2026-12-03: "generic event for every instrument of a book" |
| `db.conf`: the target's format (NY: the core call), group `3015.65`, **instrument `VACIO`** (NULL), the book's label | same |
| Flag job `GMBX0<TT>00D07`: a dummy, waits every D10 and every per-book D04 of the FE run; no `db.conf` line | BOX job expert, 2026-12-03 ("the NY version is fine") |
| LCSA report jobs, FINANCIALCHECK / ACCCHECK meshes: **not built** - open item (Juan) | BOX job expert, 2026-12-03 |
| Folder header (server, site standard, order method) and job values (host, path, user, application, calendar) from the FE run's inputs; `CreatedBy` asked every run | BOX team, 2026-10-26 |
| Every wait is a job of the FE run or of this folder; no reference token, label or display text left | - |

## Alerts - the BOX lead's three points

a. **Which alerts Tier 1 has**: the script inventories every alert construct of the reference's ALM jobs - actions in
   `If` blocks (`Action:Mail`, notifications, `-NOK` events ...), job-level notification keys, every e-mail address -
   in `out/alerts.csv` and the report. "None" is an answer too (then Tier 1's follow-up is the check meshes and the BPM
   report CSA uses - open item, Juan).
b. **Which ones the branch wants**: **all** (`alerts.keep: all`, the BOX lead's assumption; `none` drops them).
c. **Who receives them**: never the reference's teams. `alerts.recipients` maps each reference recipient to the
   target's distribution list; one not given becomes `<OPEN: <BRANCH> distribution list #n>` and the run exits 4 -
   not deliverable until given.

`--scan <folder.json> ...` lists the alerts of any folder - use it on the target's FE and ACC folders too (copied from
Tier 1, they may carry Madrid / SLB recipients).

## How to run

```bash
python3 scripts/new_run.py --branch NY_SCH --tier tier2 --env pre --area alm-jobs --name alm
# copy runs/NY_SCH/tier2-pre/alm-jobs/alm-jobs-inputs.NY_SCH.json into the run as alm-jobs-inputs.json; answer its <ask>
python3 scripts/build_alm_jobs.py runs/NY_SCH/tier2-pre/alm-jobs/alm_<YYYYMMDD>_<n>/
python3 scripts/build_alm_jobs.py --scan <FE folder.json> <ACC folder.json>          # alerts of the other folders
python3 scripts/stage_target_pr.py runs/NY_SCH/tier2-pre/alm-jobs/alm_<YYYYMMDD>_<n>/  # after the operator's yes
```

Repos attached read-only: the reference ALM repo (`cib-boxfin-t1mdalmfields`); the target ALM repo
(`docs/reference/branch-registry.csv`, column `alm_controlm_repo`) only for the PR, after the operator's yes.

## Steps

1. The FE run exists (`target.fe_run`: its `fe-jobs-inputs.json` and `out/<FE folder>.json`) - the merged one.
2. Inputs: reference (ALM JSON, token, display, template book, flag job, job confs folder), target (FE run, flag job,
   optional `books`), `controlm` (folder name, target repo, `CreatedBy` - asked), `dbconf.instrument`, `waits`,
   `alerts` (`keep`, `recipients`).
3. Run the script. Exit 1 → each `REFUSED code` says what to give. Exit 4 → the OPEN recipients: ask the operator for
   the target's distribution list(s), run again.
4. Show the operator `out/report.md` (Tier 1's ALM jobs and alerts, what the branch gets, the checks).
5. On the operator's yes: `stage_target_pr.py` and the PR on the target ALM repo (never a merge). The descriptors
   (`pre.json` / `pro.json` in `cib-auki-aukicnfgsrvc/<target repo>/`) by the operator, with the FE folder's values.
6. The BOX team deploys `out/unix/` (db.conf lines, one script per D10).

## Output - `out/`

`<FOLDER>.json` · `db.conf.proposal` · `mapping.csv` (target ← reference job, book, label, waits, families added /
dropped vs the template) · `alerts.csv` · `unix/` · `report.md`.

**Success** = exit 0: every target book has its D10, the flag waits them all, every recipient is the target's.

## Failure modes

| Failure | Detection (script code) | Handling |
|---|---|---|
| an input not given (`CreatedBy` included) | `input-missing` | ask the operator |
| no FE run / no FE folder JSON | `fe-run-missing`, `fe-folder-missing` | run box-fe-jobs-agent first |
| the template book's D10 is not there / has an `EndDate` | `template-missing`, `template-ended` | another reference book |
| the template waits something else than its book's D06 / OR-groups | `template-wait-unknown`, `template-waits-complex` | ask the BOX job expert |
| the reference flag job is not in the ALM folder | `flag-missing` | check `reference.flag_job` |
| a wait on a job neither in the FE run nor in this folder | `wait-unknown` | the FE run is not the merged one |
| a reference token / label / display left in a job | `reference-leftover` | report it - never edit `out/` by hand |
| the template's `db.conf` line missing / unreadable / without a label | `dbconf-template-missing`, `dbconf-template-unreadable`, `dbconf-template-no-label` | check `reference.env_folder` |
| a 5-argument wrapper target without `dbconf_format: pgt_prg` | `wrapper-no-label` | use the core call, as the FE run |

Exit **4** (written, not deliverable): warning `alert-recipient-open` - a reference recipient with no target list; ask
the operator for the target's distribution list and run again.

## Never

- Write the FE run, or any repo but the target ALM repo (PR only, after the operator's yes).
- Keep a reference recipient, or invent a target one.
- Copy a `CreatedBy` (developer ID) or a book description into `docs/`.

## Eval cases

[`evals/cases/box-alm-jobs.md`](../../evals/cases/box-alm-jobs.md).
