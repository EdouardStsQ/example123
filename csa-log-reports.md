# CSA log reports — how Tier 1 builds them, and what a new branch needs

`[BOX expert via operator, 2026-12-10]` From the Confluence page *CSA Logs* (derived from the source code of
`cib-efapex-gbotier1unix`, `src/appl/gm/bin/`, and the Control-M folder of `cib-boxfin-mdfinancialcheck`). The two
reports are what the BOX lead calls the branch's **alerts**: CSV files of exceptions e-mailed to CSA (operations
support). Their Control-M jobs are built by skill [`box-check-jobs`](../../skills/box-check-jobs/SKILL.md); their
scripts are a Unix port, below. No person's address is kept in this repository.

## Tier 1

| | Online — `GMBX0LCSAD01` "BOX Log Report Online" | Batch — `GMBX0LCSAD02` "BOX Log Report Batch" |
|---|---|---|
| When | 10:00 and 17:00 (`RerunSpecificTimes`), no waits | after the financial process: waits `GMBOXES00D07-OK` and `GMBOXLB00D07-OK` (the ALM flags) |
| Script / SQL | `Report_Deal_Properties_BOX.ksh` / `.sql` | `Report_BO_Validated_BOX.ksh` / `.sql` (version of tag 1.489.0) |
| Registration | `src/appl/gm/etc/Reports_BOX_Shell.txt`: `<JOB>:Y:bin:<script> $ODATE` | same |
| Checks | deals captured in the last 7 days: `NON_BO_VALIDATED` (BO status not 3.65 / 4.65 / 5.65), `MISSING_PROPERTIES` (validated, no accounting ref / doc / portfolio properties), `CANCEL REVISION` (user revision required), `CFM: TIR PROPAGATED` | engine errors (`T_BOX_LOGERROR_S`, process ≠ 1195.4), `DEAL PROPAGATION AFTER MATURITY` (> 5 days), `DEAL PROPAGATION BEFORE MATURITY`, `TIR_99999` (CFM 20330.4, IRR null / 0 / 99999), `FX OPTION Missing in BOX_FE` (trading FX options 20111.4 of the previous working day — `f_FindWorkDay(84.4, …)` — not in `BOX_FE.T_BOX_DATADEAL_S`) |
| Output | `Report_Deal_Properties_BOX_<ODATE>.csv` | `Report_Propagation_BOX_<ODATE>.csv` (header `BRANCH/FOLDER,INSTRUMENT,PROCESS,PROCESSDATE,CAPTUREDATE,DEAL_ID,LABEL,OTHERS`) |
| Directory | `/amdrprom_NAS/log/Cron` (Oracle directory `LOGCRON`, `UTL_FILE`) | same |
| E-mail | to **11 individual addresses written in the `.ksh`** (Madrid's CSA team); subject `OK …` / `ERROR …` + date; exit 1 only when SQL*Plus fails | same |
| Mail relay | `STMP_RELAY`, `USER_RELAY`, `PASS_RELAY`, `MANT_MADRID` from the `gm` user's environment (not in the repo) | same |
| History | CIBAUKI-10213 (PR #190, tag 1.439.0, 2026-06-29): `OTHERS` column, `TIR_99999`, `CFM: TIR PROPAGATED`, 3 → 11 recipients, helper `permisos_ficheros.ksh` | same |

The SQL has **no branch filter**: in an installation it reports every BOX branch of that database.

## A new branch (NY_SCH, Tier 2 — status 2026-12-10)

| Item | Tier 1 | NY | Status |
|---|---|---|---|
| Control-M jobs | `GMBX0LCSAD01` / `D02` in the financial check folder | in `cib-boxfin-nyfinancialcheck`, **NY names** (the DEV server is shared: `GMBX0LCSAD02-OK` would clash) | names asked (BOX job expert) |
| Batch waits | the two ALM flags | `GMBX0NY00D07-OK` | ✅ built (skill box-alm-jobs) |
| Online times | 10:00 / 17:00 | NY's | asked |
| Scripts + SQL | `cib-efapex-gbotier1unix` `src/appl/gm/bin` | NY copies in `cib-tiichl-gboamericasunix` `src/gmny/bin` (+ the registration line in `src/gmny/etc`, + `permisos_ficheros.ksh`) | to prepare (Devin needs `cib-efapex-gbotier1unix` read-only; the operator uploads — Devin has no access to the Tier 2 Unix repo) |
| Directory | `/amdrprom_NAS/log/Cron`, `LOGCRON` | `LOGCRON` exists in IGBOUSIB → `/amdrny_NAS/log/Cron` | ✅ operator's query, 2026-12-10 |
| Calendar (FX option check) | `84.4` "TARGET Settlement Day" | `83.4` "New York" — the calendar of branch 20007.4 (proposed) | to confirm (BOX job expert) |
| FX option check | active | NY's BOX FX is not live: keep, filter or drop | asked (BOX lead) |
| Recipients | 11 named people | NY's CSA list — a shared mailbox proposed; written only in NY's scripts | asked (BOX lead / CSA) |
| Mail relay | `gm` user's environment | the `gmny` user's | asked (Unix team) |
| Statistics job `GMBX0STADD01` | shared | wanted in Tier 2? | asked |
| BPM report / FDH | follow the check events `G010014-` / `G010012-` | NY's events registered there, and who follows them | asked (BOX lead) |

## The Unix port, when the answers are in

1. Devin reads the four Tier 1 files (`.ksh` + `.sql` of both reports) and `permisos_ficheros.ksh`, read-only, and
   writes NY's versions into the run's `out/unix-csa/`: paths (`/appl/gm` → NY's, `/amdrprom_NAS` → `/amdrny_NAS`),
   calendar, the FX option decision, recipients as **one placeholder** the operator fills on the server or in the PR
   (never committed here), the registration lines from `reports-shell.proposal`.
2. The operator uploads them to `cib-tiichl-gboamericasunix` (PR, the Tier 2 Unix team's review), as for MBJ.
3. Test in PRE-Paralelo: run the online report once by hand, check the CSV in `/amdrny_NAS/log/Cron` and the e-mail.
