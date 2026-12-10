---
name: box-check-jobs
description: Builds a new branch's check meshes from the reference branch's Tier 1 ones - the financial check folder (one "BOX FINANCIAL CHECK" barrier per product, and the CSA log report jobs) and the ACC check folder (ACC general and MTM barrier per product) - once the branch's FE, ACC and ALM jobs are built, asking every open question in its report. Use after box-alm-jobs.
---

# Build a branch's check meshes

`[operator, BOX lead, BOX experts, 2026-12-10]` The BOX lead's "alerts" for a new branch are the **check meshes** and the
**CSA log reports**: in Tier 1, `cib-boxfin-mdfinancialcheck` (`JACD-T1MDFINANCIALCHECK-BOXFE-100068124`) and
`cib-boxacc-t1mdacccheck` (`JACD-T1MDACCCHECK-BOXAC-100068125`), Madrid + SLB. Their barrier jobs emit global events
(`G010014-…`, `G010012-…`) that the BPM report CSA uses and FDH follow; the two CSA reports e-mail their CSVs to CSA.
None of these jobs carries a mail action: the distribution list is inside the report scripts
([`csa-log-reports.md`](../../docs/reference/csa-log-reports.md)). A separate skill, so FE / ACC / ALM are not touched.

**Script:** `scripts/build_check_jobs.py` (standard library, read-only helpers from `build_fe_jobs.py`). Tests:
`scripts/tests/test_build_check_jobs.py`.

## What Tier 1 has (Devin, read-only, 2026-12-10)

| Mesh | Per branch and product | Shared |
|---|---|---|
| Financial check | `GMBX<p><RT>00D04` "BOX FINANCIAL CHECK - <branch> - <product>" (depos: legacy `GMBOX0113D01` Madrid / `D02` SLB), dummy, waits every book's **D06** | `GMBX0LCSAD01` CSA online report (10:00 / 17:00), `GMBX0LCSAD02` CSA batch report (waits both ALM flags), `GMBX0STADD01` statistics |
| ACC check | `BOX_ACCOUNTNG_GENERAL_<branch>_<PROD>` (waits **D07**) and `GMBX<p><RT>00D05` MTM (waits **D09**; depos: legacy `GMBOX1<RT>00D05`, waits **D08**), dummies | `GMBX7SPECD01/02`, `GMBX3SPECD01` tactic scripts (Madrid / LATAM) - not copied |

No `If` / mail / notify setting on any job (`scripts/build_alm_jobs.py --scan`: 0 alerts in both folders).

## The rules

| Rule | Source |
|---|---|
| A reference barrier → the target's: waits the same step of **every target book** of that product, from the target's runs; a product the target does not run → not built, listed | Tier 1 pattern |
| Names: `renames` for the legacy ones (asked), else the token / branch swapped (`GMBX3LB00D04` → `GMBX3<TT>00D04`, `…_SLB_IRS` → `…_<TT>_IRS`); a name equal to a Tier 1 job is refused (the DEV Control-M server is shared: events would clash) | Devin 2026-12-10 |
| CSA reports: built only once their target names are given; the batch report waits the target's ALM flag; the online one at the target's times; the statistics job only if wanted (`SKIP`) | Confluence "CSA Logs", 2026-12-10 |
| Folder and job values from the target's FE run inputs; `CreatedBy` asked every run | BOX team, 2026-10-26 |

## The questions it asks (OPEN in `report.md` until answered in the inputs - exit 4)

| Input | Question | Owner |
|---|---|---|
| `renames` | the target's names of the legacy-named checks (depos financial check, depos MTM) | BOX job expert |
| `csa_reports.names` | the target's names of the CSA online / batch report jobs (and `SKIP` for statistics if not wanted) | BOX job expert |
| `csa_reports.online_times` | the online report's times for the target | BOX lead |
| `csa_reports.recipients` | the target's CSA distribution list (a shared mailbox preferred) - goes into the target's report scripts | BOX lead / CSA |
| `csa_reports.smtp_relay` | the mail relay of the target's Unix user | Unix team |
| `csa_reports.calendar_pk` | the previous-working-day calendar of the FX option check (Tier 1 `84.4` TARGET; the branch's own calendar proposed) | BOX job expert |
| `csa_reports.fx_option_check` | keep / filter / drop "FX OPTION Missing in BOX_FE" while the target's BOX FX is not live | BOX lead |
| `csa_reports.bpm_owner` | who registers the target's check events in the BPM report / FDH, and who follows them | BOX lead |
| (ACC check) the target repo | it may not exist yet - ask the BOX job expert to create it | BOX job expert |

## How to run

```bash
python3 scripts/new_run.py --branch NY_SCH --tier tier2 --env pre --area check-jobs --name financialcheck
# copy runs/NY_SCH/tier2-pre/check-jobs/check-jobs-inputs.financialcheck.NY_SCH.json into the run as
# check-jobs-inputs.json; answer its <ask>
python3 scripts/build_check_jobs.py runs/NY_SCH/tier2-pre/check-jobs/financialcheck_<YYYYMMDD>_<n>/
python3 scripts/stage_target_pr.py runs/NY_SCH/tier2-pre/check-jobs/financialcheck_<YYYYMMDD>_<n>/  # after the yes
```

The same with `--name acccheck` and `check-jobs-inputs.acccheck.NY_SCH.json` for the ACC check (once its repo exists).
Repos read-only: the reference check repos; the target's (registry `fincheck_controlm_repo` / `acccheck_controlm_repo`)
only for the PR, after the operator's yes.

## Steps

1. The target's FE, ACC and ALM runs exist (`sources`), the merged ones.
2. Inputs: `mesh`, reference (folder JSON, token, display), target (token, display), `sources`, `controlm` (folder,
   repo, `CreatedBy` asked), `renames`, `csa_reports`.
3. Run. Exit 1 → each `REFUSED code` says what to give. Exit 4 → the folder is written with what is decided; show the
   operator the report's *Open questions* and send them to their owners; run again when answered. A PR with exit 4 is
   the operator's choice (e.g. the barriers now, the CSA jobs later).
4. Show `out/report.md`; on the operator's yes, `stage_target_pr.py` and the PR on the target repo (never a merge).
5. The CSA report scripts are a Unix port, not this skill: `csa-log-reports.md` (`reports-shell.proposal` gives their
   registration lines).

## Output - `out/`

`<FOLDER>.json` · `mapping.csv` (target ← reference job, kind, waits) · `reports-shell.proposal` (CSA jobs, when built)
· `report.md` (Tier 1's jobs, what is built, what is not, the open questions, the checks).

**Success** = exit 0: every barrier built for every product the target runs, every question answered.

## Failure modes

| Failure | Detection (script code) | Handling |
|---|---|---|
| an input not given (`CreatedBy`, `sources.acc_run` for the ACC check …) | `input-missing` | ask the operator |
| `mesh` not financialcheck / acccheck | `mesh-bad` | fix the input |
| a source run or the reference folder not there | `source-run-missing`, `reference-missing` | build that run first / check the path |
| a reference barrier waits something else than its branch's per-book step | `reference-wait-unknown` | ask the BOX job expert |
| a legacy-named check without its target name | `name-unmapped` | ask the BOX job expert (`renames`) |
| the batch report's ALM flag not given or not built | `csa-batch-waits` | run box-alm-jobs; give `csa_reports.batch_waits` |
| a wait on a job not in the target's runs or this folder | `wait-unknown` | the runs are not the merged ones |
| a target name equal to a Tier 1 or target job | `name-clash` | another name (shared Control-M server) |
| a reference token / display left | `reference-leftover` | report it - never edit `out/` by hand |
| nothing could be built | `nothing-built` | check the reference token / display |

## Never

- Copy a reference recipient, or put a person's address in this repository (the list goes into the target's report
  scripts, in the Unix repo).
- Write the FE / ACC / ALM runs, or any repo but the target check repo (PR only, after the operator's yes).

## Eval cases

[`evals/cases/box-check-jobs.md`](../../evals/cases/box-check-jobs.md).
