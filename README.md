# ALM jobs — NY_SCH, Tier 2 PRE

Skill [`box-alm-jobs`](../../../../skills/box-alm-jobs/SKILL.md) (`scripts/build_alm_jobs.py`), run after the FE jobs
([`../fe-jobs/README.md`](../fe-jobs/README.md)). Found missing on 2026-12-03: neither the FE nor the ACC agent reads
Tier 1's ALM folder.

| Topic | NY | Source |
|---|---|---|
| Group | `3015.65` "Update ALM values BOX", event `4057.65` — present in IGBOUSIB | operator's query, 2026-12-03 |
| Reference | SLB's part of `cib-boxfin-t1mdalmfields` (template book 15, flag `GMBOXLB00D07`) | Devin, 2026-12-03 |
| Jobs | 18 × `GMBX0NY<bk>D10` (the books of the merged FE folder) + flag `GMBX0NY00D07` | BOX job expert, 2026-12-03 |
| db.conf | core call, group 3015.65, instrument **VACIO** (NULL), label `XNY<bk>` | BOX job expert, 2026-12-03 |
| Folder / repo | `JACD-T2USALMFIELDS-BOXFE-100068124` / `cib-boxfin-t2usalmfields` | BOX job expert, 2026-12-03 |
| Alerts | Tier 1's inventoried by the run; **all kept**; recipients = NY's distribution list (asked after the first run) | BOX lead, 2026-12-09 |
| Not built | LCSA report jobs (`GMBX0LCSAD02`), FINANCIALCHECK / ACCCHECK meshes — open items, Juan | BOX job expert, 2026-12-03 |

`alm-jobs-inputs.NY_SCH.json`: NY's known values and the `<ask>` ones (copied into each run).
