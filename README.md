# Check meshes — NY_SCH, Tier 2 PRE

Skill [`box-check-jobs`](../../../../skills/box-check-jobs/SKILL.md) (`scripts/build_check_jobs.py`), run after the FE,
ACC and ALM jobs. What the BOX lead calls NY's "alerts" (2026-12-10): the financial check and ACC check meshes, and the
CSA log reports ([`csa-log-reports.md`](../../../../docs/reference/csa-log-reports.md)).

| Mesh | NY repo / folder | Inputs | Status |
|---|---|---|---|
| Financial check | `cib-boxfin-nyfinancialcheck` / `JACD-T2USNYFINANCIALCHECK-BOXFE-100068124` | `check-jobs-inputs.financialcheck.NY_SCH.json` | barriers buildable now (depos name asked); CSA report jobs once named |
| ACC check | **no repo yet** (proposed `cib-boxacc-t2usnyacccheck`) | `check-jobs-inputs.acccheck.NY_SCH.json` | waits the repo and the depos MTM name |

Every open question is an `<ask>` in the inputs and is listed in each run's `out/report.md` until answered.
