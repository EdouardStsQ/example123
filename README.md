# Scripts

Runnable code that belongs to this repo. A sibling of `skills/` and `agents/`, per the convention in
[`../skills/README.md`](../skills/README.md): one script per purpose, named for what it does, never
nested inside an agent's folder.

| Script | Purpose | Run by |
|---|---|---|
| **`render_sql.py`** | Builds a run's four SQL files from the templates and `03-sql/values.json`, after checking every value; then runs the validator | the agent, whenever `values.json` or the evidence changes — **the only way SQL is produced** |
| `validate_run_output.py` | Mechanical checks on a run folder — the charter's hard rules, expressed as code; re-renders the SQL and fails any hand edit | the renderer, a human, or CI |
| **`set_up_book_labels.py`** | Skill `set-up-book-labels`: a branch's book labels and dummy label in the target — checks what exists (Q-10f), writes `books-register.csv`, and the inserts for the missing ones (`book-labels-PROPOSAL.sql`) for the BOX FE team | the agent (FE before step 11; the jobs agent reads the register); `render_sql.py` calls it for step 11 |
| **`parse_job_confs.py`** | An environment's `db.conf` + `shell.conf` → `jobs-inventory.csv`: one row per job line, BOX/GBO/other (by name **or** by what it runs — old names found), name decoded (family, token, book, step), banner, `f_ExecuteGroup` arguments (and the core `p_ExecuteGroup`'s, 2026-10-07) | the jobs agent (J-R1, J-T5), on `runs/_reference/<env>/` |
| **`find_jobs.py`** | LIST answers: executed BOX jobs by side (FE / ACC) / product / branch from `jobs-inventory.csv` — old names found by their `db.conf` arguments — and, with `--controlm <repo dirs>`, their **order** from the Control-M JSON events | the jobs agent (EXPLAIN list questions; GAP J-R4) |
| **`explain_job.py`** | skill `explain-box-job`: one job at overview depth from files only — Control-M folder / waits / emits (any folder repo given), executed `db.conf` / `shell.conf` binding, group and events by name from the repo DML (newest release) | `box-fe-jobs-agent` (mid-run questions, `pending-questions.md`); optional for the jobs agent's EXPLAIN |
| **`unix_package.py`** `[2026-10-08, 10-09]` | An agent's conf proposal(s) → `out/unix/`: `job_unix.sh` (`delete_jobsBX.ksh` + `add_new_jobs.ksh` per conf, `cp <templates>/db_job` / `shell_job` + `chmod 755` per job), `db_nuevo.conf`, `db_delete.txt`, the target's copies of the reference `delete_jobsBX.ksh` / `add_new_jobs.ksh` (etc folder replaced, author line out) — the BOX team's Tier 1 package format | `box-fe-jobs-agent` (via `build_fe_jobs.py`), later `box-acc-jobs-agent` |
| **`build_alm_jobs.py`** `[2026-12-09]` | Skill `box-alm-jobs`: a branch's ALM update jobs (one "Update ALM values BOX" D10 per book + the ALM flag job) from the reference's part of the Tier 1 ALM folder, after the FE jobs (reads the FE run, never writes it) — folder JSON, `db.conf` (instrument VACIO), mapping, Tier 1's alerts inventoried and kept with the target's recipients (`alerts.csv`), Unix package, report; `--scan` lists the alerts of any folder | skill `box-alm-jobs` (after `box-fe-jobs-agent`) |
| **`build_check_jobs.py`** `[2026-12-10]` | Skill `box-check-jobs`: a branch's check meshes (financial check: a barrier per product + the CSA log report jobs; ACC check: ACC general + MTM barrier per product) from the reference branch's Tier 1 jobs, waits rebuilt from the target's FE / ACC / ALM runs; every open question (names, CSA recipients, relay, calendar, FX option check, BPM / FDH) in the report until answered | skill `box-check-jobs` (after `box-alm-jobs`) |
| **`new_run.py`** `[2026-10-09]` | A new versioned run folder `runs/<BRANCH>/<tier>-<env>/<area>/<name>_<date>_<n>/` (+ `RUN.md`, `RUNS.md`); `--freeze`, `--list`, `--from` | every agent's run (first: `box-fe-jobs-agent`, skill `box-fe-technical-test`) |
| **`fe_test_sql.py`** `[2026-10-13]` | Module (no CLI): the SQL shared by the FE tests - the checks after each key step, the diagnosis of a step that wrote nothing (group → events → `TXFUNCNAME` → the packages' filtering lines), the INSTRUMENT text check, where the static tables live (`T__OBJ_DEF_S`), GBO vs BOX product financial data by `FRONT_ID` (technical test - to move to the crosswalk key, ADR 0029) | `fe_tech_test.py`, `fe_reconcile.py` |
| **`fe_assess.py`** `[2026-11-25, ADR 0030]` | The standard GBO vs BOX FE assessment of a run: the CLEAN set (same legs, deal data, current interest flow, inputs; the rest counted as missing data), every field compared and classed by `docs/reference/fe-recon-rules.csv` (rebooked, by design, to confirm, conventions, functional; else `DIFF - unexplained`); `03-assessment.md` (counts) + `local/<date>-<p>-assessment.xlsx` | skill `box-fe-parallel-test` |
| **`xlsx_lite.py`** `[2026-11-25]` | Module (no CLI): write a simple .xlsx (sheets, header bold / frozen / filtered, numbers as numbers) with the standard library | `fe_assess.py` |
| **`fe_reconcile.py`** `[2026-10-09]` | GBO vs BOX FE reconciliation (basics): `pack` writes the GBO / BOX extraction queries from `docs/reference/gbo-box-fe-field-map.csv`; `compare` reconciles the returned CSVs per key and field (tolerances), and for the parallel test follows each break day to day (`04-breaks.csv`). Trades paired on the GBO `DEAL_ID` (BOX's through the AUKI migration crosswalk, `sql/05-crosswalk-checks.sql` first; duplicate keys counted) `[2026-11-24, ADR 0029]` | skills `box-fe-y-test`, `box-fe-parallel-test` |
| **`fe_tech_test.py`** `[2026-10-09]` | The FE technical test pack: PROD extracts, DEV static check by alias, the DEV-only bypass (patch + rollback from the DEV export), run card, checks, results | skill `box-fe-technical-test` |
| **`stage_target_pr.py`** `[2026-10-09, 10-21]` | A run's folder JSONs → `out/pr/<repo>/projects/<repo>.json` + `pr-summary.md` (vs the repo's current file) — the operator's yes / no before the PR on the target's own repo (ADR 0012); refuses a frozen run (`run-frozen`: the PR step comes before the freeze) and a run with `test_values` | `box-fe-jobs-agent`, `box-acc-jobs-agent` (Step 7) |
| **`build_fe_jobs.py`** | `box-fe-jobs-agent`: a new branch's FE `db.conf` lines + Control-M folder JSON for one instrument, copied from a reference branch's executed chain (renamed, re-wired per book, re-hosted); refuses with the input to ask for | the agent, on `runs/<BRANCH>/<env>/fe-jobs/<instrument>/` |
| **`build_acc_jobs.py`** `[2026-10-21]` | `box-acc-jobs-agent`: a new branch's ACC Control-M folder, `shell.conf` (`mbjbox.sh`) for every per-book step, `db.conf` core calls for the branch-level steps, the MBJ rows as four SQL files (rehearsal / config / verify / rollback; PKs from `mbj.pk_call`, labels by code), the Unix package — from a reference's ACC folder, conf files and MBJ rows (J-R2) and the FE agent's `acc-handoff.json`; MIC end-of-day decisions asked per instrument; a `db.conf` call holding `:` refused (`dbconf-colon`); a step with no MBJ row → `mbj.missing_rows` (`from:<job>` / `<OPEN …>`); `test_values` → TEST banners, rehearsal / config blocked, exit 4; refusals name the input to ask |
| **`regress_fe_jobs.py`** `[2026-10-20, ACC runs 2026-10-21]` | `box-fe-jobs-agent`'s and `box-acc-jobs-agent`'s regression check: a finished run rebuilt from its own answers in a temporary copy (the run is not written; relative input paths kept; `--as-of` the run's date, `--map` another session's repo paths) and every file of `out/` compared — exit 0 identical, 1 a deliverable differs (diff shown), 2 usage / the rebuild refused |
| **`render_acc_sql.py`** `[2026-10-28, ADR 0022]` | `sigom-box-acc-configs-agent` phase 2: a branch's BOX ACC configuration as SQL from `03-sql/acc-values.json` (every value with its source): `--precheck` (read-only: auth code, group, routine signatures, sequences ahead, NOT NULL columns, codes / conditions present, `.65` range free), then — only with the precheck's `ACC PRECHECK OK` output for the same values — rehearsal (ROLLBACK), config (COMMIT, no problem only), verify; `--rollback` from the config's output (+ `global_pk_rollback.sql`). PKs: the table's sequence + the installation's fraction; global objects `.65`: created in DGBOBOX (`global_only` run, `"sequence"`), `--export` there, `--import <export output>` in the target (`"imported"`), `--import-rollback` — ADR 0027 (`next-free` / a range: history). Refusals name the field (`value-open`, `value-masked`, `pp-clash`, `pp-condition-not-in-local`…). Tests: `scripts/tests/test_render_acc_sql.py` | the agent (kickoff `prompts/tier2-sql.md`); the operator runs the files |
| **`check_acc_gap_run.py`** `[2026-11-13]` | `sigom-box-acc-configs-agent` phase 1: is a gap run finished? The matrix, report and Net CCS handover have every template section, no `{{…}}` left, every CSV they name in `01-evidence/`, a scope line that adds up (in scope = Valid + InValid + OPEN), and outside DEV the global objects marked for DGBOBOX (ADR 0027). Exit 0 OK / 1 FAIL. Tests: in `test_render_acc_sql.py` | the agent, before it says a gap run is done |
| **`fixed_width.py`** `[2026-11-18, ADR 0028]` | Module (no CLI): a fixed-width report's layout (`layout.csv`: positions, widths, allowed values, sensitive fields - checked contiguous) and its records | `check_fixed_width.py`, `compare_fixed_width.py`, `check_report_run.py` |
| **`check_fixed_width.py`** `[2026-11-18, ADR 0028]` | Is a report file exactly its layout? Every record the layout's length, every field allowed, left-aligned, dates valid; names a TRIMSPOOL-trimmed record; counts per field (sensitive fields: distinct count only), duplicates, line endings. `CHECK OK|FAIL`. Exit 0 / 1 | `box-report-migration-agent` (build, parallel run) |
| **`compare_fixed_width.py`** `[2026-11-18, ADR 0028]` | The same report from GBO and BOX: trade ids mapped to the common key (`--gbo-ids` / `--box-ids`), `--only` the products in scope, byte-identical records matched as a multiset, the rest paired by key fields; differences per field and per instrument, classed by `--expect` (decision / deviation ids); counts only, sensitive values hashed; `--detail` refused inside the repo. `UNEXPLAINED|<n>`. Exit 0 / 3 / 1 / 2 | `box-report-migration-agent` (parallel run) |
| **`check_report_run.py`** `[2026-11-18, ADR 0028]` | Is a report-migration run finished? The report folder complete (layout loads), `02-field-matrix.csv` (every seed row and field, sources evidenced or OPEN with a decision, ids known, evidence files present), `03-gap-report.md` sections, no trade-level file outside `local/`; `--go-live`: every decision / deviation decided, no OPEN, a comparison `UNEXPLAINED|0`. Tests: `scripts/tests/test_report_migration.py` | the agent, before it says a step is done |
| **`db_relay.py`** + **`relay_ask.py`** `[2026-10-28, ADR 0021 — PROPOSED, no agent uses them yet]` | The DB relay, **nothing to install** (Python standard library, git, SQL\*Plus). `db_relay.py` on the operator's PC, in a clone of its own: watches the agent's branches (`--watch --branches "devin/*"`, one `git ls-remote` every 10 s), runs each new query request (`runs/**/relay/*.sql`) **read-only** through SQL\*Plus (guard: one `SELECT` / `WITH`, no DML / PL/SQL / package function / db link; `SET TRANSACTION READ ONLY`, rollback, exit on error, row cap, time limit) with the account `docs/reference/db-routes.csv` gives, writes the CSV in `01-evidence/` + a log, pushes them back; passwords in Windows Credential Manager (`--save-passwords`) or memory; `--check`, `--once`, `--forget`, `--review`. `relay_ask.py` in the agent's session: one call per batch — checks, pushes, waits, prints the answers (exit 0 / 1 / 2 refused before sending / 3 no relay → manual). Skill `run-db-queries`; tests `scripts/tests/test_db_relay.py` | the operator (test: `runs/NY_SCH/tier2-dev/relay-test/README.md`); the agents once approved |
| **`run_metrics.py`** | Effort and data statistics for a run, counted from its folder → `06-run-metrics.md` | the agent, at the end of a run |
| `evidence_to_sql.py` | The CSV reader and number normaliser the other two share; its CLI still prints SQL literals for ad-hoc use | imported; rarely run by hand |

---

## `render_sql.py` `[2026-09-24, ADR 0006]`

```bash
python3 scripts/render_sql.py runs/NY_SCH/tier2-pre/ --precheck   # pre-step P1 (PK) only
python3 scripts/render_sql.py runs/NY_SCH/tier2-pre/              # everything, once P1 printed OK
```

**Pre-steps `[BOX Lead review, 2026-09-25]`** — the procedure is the skill
[`resolve-fe-config-prechecks`](../skills/resolve-fe-config-prechecks/SKILL.md). `--precheck` needs only `run` and `environment`. The full render then **refuses** until
`01-evidence/Q-P1-pk-precheck.txt` ends in `PK PRECHECK OK - auth code <code>` (`pk-precheck-missing`,
`pk-precheck-not-ok`), and — for step 11 — until the book folder of skill `set-up-book-labels` is complete:
it re-evaluates `books/` with `set_up_book_labels.py` (`book-setup-missing`, `book-setup-invalid`,
`book-labels-pending`, `book-labels-disagree`). `values.json` `prechecks` is refused (`values-moved`).
Every run appends to `03-sql/render-log.csv`.

Reads `03-sql/values.json` (shape: `agents/sigom-box-fe-configs-agent/templates/values.example.json`),
`00-inputs.md`, `00-decisions.md`, `02-findings.md`, `01-evidence/Q-04c-quote-ref-column-gbo.csv`,
`Q-04c-quote-ref-column-counts.csv`, `Q-06c-accrual-exceptions-emit.csv` and `Q-G3d-columns.csv`.
Writes `<BRANCH>-<env>-{rehearsal,config,verify,rollback}.sql` and `render-report.md` into `03-sql/`,
then runs the validator. Exit `0` clean · `1` refused or validator FAIL · `2` bad invocation · `3`
nothing to render (steps 2–5 not all ready). **Nothing is written when anything is refused.**

**What it refuses** (each REFUSED line names the JSON path and the fix): a `<placeholder>`, `TODO` or
`TBD`; a value without a source, or a source naming no query, input or decision; a decision cited but not
in `00-decisions.md`, or signed by no named person with a role and date; a status that differs from
`02-findings.md` or is not canonical; a held step that names no one it waits on; any value that
disagrees with `00-inputs.md`; four owners that are not four different objects; step 1 not
`CONFIRMED_ABSENT`, or 4b/8/9/10 reopened; step 6 or 12 rows that are not exactly one per approved
instrument; a step-6 column missing, misspelt, or NULL where NOT NULL; `LIMIT_ERRORS` not a whole number
> 0; the dummy book equal to a real book, or without its decision; step 14a instruments neither present
nor created, or created twice; a count that disagrees with its CSV; an unresolved quote reference; a
column the templates write that the target lacks, a NOT NULL column they do not write, a DESCRIPTION
longer than its column (Q-G3d); non-ASCII output.

**What it guarantees** is listed in the charter (*The SQL is rendered, never written*) and the templates
README. Held optional steps (6, 7, 11, 12, 14a) render a **DRAFT**: the config file stops on its first
statement; the rehearsal still runs.

---

## `parse_job_confs.py` `[2026-10-01]`

```bash
python3 scripts/parse_job_confs.py runs/_reference/tier1-prod/    # holds db.conf and/or shell.conf
```

Reads the files as saved (unchanged copies from the Unix app tree). Writes `jobs-inventory.csv` beside them
and prints counts by file, family, naming, token and scope. A commented-out job is kept (`active=N`).
Classed **BOX** by name (`GMBX…`, `GMBOX…`), by `mbjbox.sh`, by a `BOX_SYS/FE/ACC` schema in the call, or by
a `BOX` banner (`box_reason` says which); `GMGB…` is always GBO. Decodes only what a line says — nothing
inferred. **`bound_in`** says when an active job is in **both** files (`db.conf+shell.conf`); then **`executed`** is
`N-legacy` on its `db.conf` row — the `shell.conf` line runs (ACC via MBJ) `[stated: BOX dev]` and **`dup_in_file`** when it is twice in one file; the summary
counts both and prints, per `GMBX<n>`, the `db.conf` instrument constants it calls (a check on the family
table). Exit `0` ok · `1` no conf file · `2` bad invocation.

## `find_jobs.py` `[2026-10-01]`

```bash
python3 scripts/find_jobs.py runs/_reference/tier1-prod/ --side FE --product depos --branch SLB \
    --controlm ../cib-boxfin-t1mdslbfe ../cib-boxfin-mdfinancialcheck --out /tmp/fe-depos-slb
```

Executed rows only (a `db.conf` line marked `N-legacy` is skipped). FE = `db.conf`, ACC = `shell.conf` +
`mbjbox.sh`. Product by `GMBX<n>` **or** the `db.conf` instrument constant; branch by token **or** the `db.conf`
branch constant (Madrid, SLB built in; others `--token` / `--branch-const`). With `--controlm`: folder, file:line,
events waited for / emitted, `after_selected`, `after_outside`, and `order` = longest-path level over the listed
jobs (`-` = not in the repos given, `cycle` = circular wait). Prints markdown; `--out` also writes `.csv` + `.md`.
Exit `0` ok · `1` no / old inventory · `2` bad argument.

## `build_fe_jobs.py` `[2026-10-02]`

```bash
python3 scripts/build_fe_jobs.py runs/NY_SCH/tier2-pre/fe-jobs/depos/
```

Reads `fe-jobs-inputs.json` (shape: `agents/box-fe-jobs-agent/templates/fe-jobs-inputs.example.json`), the reference
`jobs-inventory.csv` + `db.conf`, the reference Control-M JSON, the target books register and J-R3b. Writes `out/`:
`db.conf.proposal`, `<FOLDER>.json`, `mapping.csv`, `report.md`. Refusals: `input-missing`, `rename-missing`,
`external-event-unmapped`, `constant-unmapped`, `wait-unresolved`, `chain-cycle`, `target-name-exists`, … — each names
what to ask. Exit `0` written · `1` refused (nothing written) · `4` written with OPEN lines (target wrapper without
the label argument).

`[2026-10-06]` When renames or external events are missing it also writes `pending-questions.md` in the run folder:
per question, the emitter, its folder and repo file:line, what it is, side · product · level and a suggested answer
(reads `reference.controlm_other`, `reference.dml_repos`, `reference.mbj_csv`, `target.instruments` when given — all
optional). Once all are answered it says "None".

`[2026-10-06]` **Prerequisite folders and descriptors.** `prerequisites[]` (e.g. the load prices): the jobs the copied
chain waits for, and theirs, go to `out/<PREREQ_FOLDER>.json` (old names → `GMBX0<TT>00D01`, `D02`… in chain order) and
their `db.conf` lines first in the proposal. `reference.descriptor_dir` / `prerequisites[].descriptor_dir` (the
environment config repo's `<repo>/<env>.json`): their `Add eventsToWaitFor` count as waits; the entries are re-pointed
to `out/descriptors/<folder>/<env>.json`; a reference environment value or a one-book entry is listed for review.
New refusals `prerequisite-missing`, `prerequisite-not-linked`, `descriptor-missing`, `target-name-duplicate`
(with the next free name in `pending-questions.md`).

`[2026-10-06]` **Data Lake and GBO.** `datalake.reference_json` / `target_json` (the Data Lake Control-M JSONs): a
template-book job waiting for its book's Data Lake job waits, per target book, for the target's Data Lake job of the
same type whose `book_vr` is the book's label description (`datalake.book_map` overrides; none → `datalake-book-unmapped`
with the closest books). `target.env_folder` (the target's job confs, parsed): for a GBO wait, the target's job whose
function looks the same is proposed (INFERRED), and a generated name already in it is refused (`target-name-exists`,
2026-10-07). Descriptor entries of the other reference books, when the template
book has one, are covered by it (listed, not asked).

`find_jobs.py --product <p> --references` `[2026-10-06]`: per onboarded branch, its FE / ACC jobs for the product — the
reference to copy an instrument from. Product `cds` added (found by `CST_PK_CDS` only).

`[2026-10-07]` **BOX expert review fixes.** Instrument scope (another instrument's job is not copied; a wait on it
inherits that job's waits; kept and renamed if `instrument-plan.csv` says `built` / `done`; OR-groups deduplicated);
every event renamed (`If` → `Event:Add` `-NOK` too); ended = past EndDate no descriptor deletes; descriptors of every
entry type (`Replace`, `Assign`, `Add`, `Delete`) with per-environment values `controlm.env.<env>` (Host never guessed;
others copied "to confirm"; `StartDate`); Data Lake waits keep `IAUKI` (PRE) / `PAUKI` (PRO); old-name rename suggested
from new-named siblings of the same group; `keep-reference-event` refusal; `target.dbconf_format: pgt_prg` (core call
`PGT_PRG.Pkg_BatchProcess.p_ExecuteGroup`, T:P, 8 arguments as Mexico's with the BOX job expert's corrections: branch
constant `<wrapper>.PKG_GMBATCHPROCESS.<branch_const>` on every line (never the PK, 2026-10-22; checked in J-E4), `CST_PK_VACIO` → NULL, time `to_char(sysdate,'RRRR-mm-DD HH24'||CHR(58)||'MI'||CHR(58)||'SS')`; no OPEN
line);
GBO look-alikes ranked by first argument value (`constant_values`).

## `explain_job.py` `[2026-10-06]`

```bash
python3 scripts/explain_job.py runs/_reference/tier1-prod/ GMBOX0028D01 \
    --controlm <FE folder repo> <ACC folder repo> --dml <cib-boxfin-dbboxfe> <cib-boxacc-dbboxacc> [--mbj J-R2.csv]
```

Markdown card per job (L1 Control-M, L2 binding, L3 group and events; names CONFIRMED, meanings INFERRED; a job that
runs no group shows its call, e.g. `F_VERIFYCURRPAIRINDEX(CST_CURR_PAIR…)`). No database.
Refusals `inventory-missing`, `path-missing`. Exit `0` · `1` refused · `2` bad argument.

---

## `validate_run_output.py`

```bash
python3 scripts/validate_run_output.py runs/NY_SCH/tier2-pre/
python3 scripts/validate_run_output.py runs/NY_SCH/tier2-pre/ --strict --quiet
```

Exit `0` when there are no FAILs, `1` otherwise. `--strict` promotes WARN to FAIL; `--quiet` hides INFO.
No dependencies beyond the standard library.

### Why it exists

Every gate in the charter is prose that a model evaluates **about its own output**. A model that
misreads a rule once will misread it the same way again — which is exactly what happened: the same class
of defect recurred across five drafts. These checks run identically every time and do not get tired.

**Each check encodes a defect this project actually produced.** Nothing here is hypothetical.

### What it checks

**SQL** (`03-sql/*.sql`) — the config file

| Check | Catches |
|---|---|
| `no-ddl` | `CREATE`/`ALTER`/`DROP` in the config script — hard rule 4 |
| `pk-bare-nextval` | `SQ_BOX_FINANENG*.NEXTVAL` without `F___SEQUENCE` — drops the auth-code fraction |
| `pk-no-sequence-call` | INSERTs with no `F___SEQUENCE` anywhere — i.e. literal PKs |
| **`auth-code-not-asserted`** / **`pk-not-checked`** / **`auth-code-mismatch`** | *2026-09-23, expert point 1.* No `c_expected_fraction`, or no `chk_pk()` before the first INSERT; an allocation without `chk_pk()`; an expected fraction that is not `TARGET_AUTH_CODE`'s |
| **`source-column-wrong`** / `source-column-missing` | *Point 2.* `FK_SOURCE_BACK ≠ 586.4`, or `FK_SOURCE_FRONT ≠ SOURCE_FRONT` — run 3 copied GBO's `9.4`/`11.4` |
| **`config-reads-other-schema`** | any `DEVENG`/`PGT_*`/`GOM_GLB_SYS` reference in the config script — the applying account sees `BOX_FE` only |
| **`quote-refs-not-generated`** / **`quote-refs-not-evidence`** | *Point 3.* step 4 without a `v_quote_refs` list, or a list ≠ Q-04c's CSV column `QUOTE_REF_COLUMN` |
| **`exceptions-not-evidence`** | step 7's rows ≠ Q-06c's CSV filtered to `BRANCH_PK` and the approved instruments |
| `runtime-set-no-guard` | a set read from `DEVENG` at runtime with no count guard (legacy; the config may not read `DEVENG` at all now) |
| **`branch-fk-copied`** / **`branch-fk-not-branch`** | *Point 4.* steps 7/11/12 writing `r.FK_BRANCH` or any value ≠ `BRANCH_PK` — run 3 wrote the GBO branch config `141.35` |
| **`conf-by-book-no-dummy`** | *Point 5.* step 11 without the `DUMMY_BOOK_LABEL` row per instrument |
| `insert-select-from-gbo` | **`INSERT … SELECT … FROM DEVENG`** — whole GBO rows, identity columns included (a cursor that reads one mined column is not this) |
| `insert-no-column-list` | an INSERT without an explicit column list |
| `identity-single-constant` | one `FK_OWNER_OBJ` across many INSERTs — the walk spans three screens |
| `identity-sampled-from-target` | `FK_OWNER_OBJ`/`FK_EXTENSION` read with `SELECT … INTO` from a table, in any dress |
| `curve-fk-literal` / **`curve-fk-null`** / `orphan-curve` | a literal in `FK_CURVEMAN`/`FK_CURVEACC`; **NULL there (both `NOT NULL` — ORA-01400)**; a curve the header never points at |
| `commit-vs-rollback` | a committing pre-commit procedure in a script that also relies on `ROLLBACK` |
| `precommit-wrong-package` | a pre-commit called through an invented package |
| `step8-null-curves` | step 8 emitted without its curve values |
| `insert-order` | a child INSERT before its parent |
| `insert-for-no-insert-step` | a statement for 1, 4b, 9, 10, 13 or 14b |
| `step-row-count-mismatch` | a header's row count ≠ what the step emits (loop-aware; runtime and nested sets reported `INFO`) |
| `instrument-out-of-scope` | an instrument PK not in `APPROVED_INSTRUMENTS` in steps 6, 7, 8, 11, 12, 14a — read from instrument positions only (`FK_INSTRUMENT` values), so a strategy or basis PK can no longer trip it |
| `sql-no-step-headers` (+ WARNs) | no `-- STEP n` blocks, or no `If wrong` line |
| **`cursor-field-undeclared`** | *Run 4.* `r.instrument` where the cursor's `SELECT` named the field `FK_INSTRUMENT` — PLS-00302, the block does not compile |
| **`identity-wrong-object`** | *Run 4.* the Config owner on a table that has its own object (curve, quote link, allowed errors, Days Matured) |
| **`dummy-is-a-book`** | *Run 4.* step 11 writing a single label — dummy and real book the same row |
| **`curve-precommit-missing`** / **`no-existing-row-guard`** | no `P_ENGFixingCurve_PreCommit`; steps 11/12/14a inserting without first counting that table's rows **and testing the count against 0** (the rollback relies on it) |
| **`step-header-incomplete`** / **`step-without-header`** | a step that writes rows without a *Source*, *Findings* and *If wrong* line — or with no header at all |
| **`local-procedure-in-sql`** | *Run 5.* `chk_pk(...)` (or any block-local procedure/function) inside an INSERT — PLS-00222/00231, the block does not compile |
| **`guard-placebo`** | *Run 5.* a row guard that cannot fire (`IF c_… = -1`); `no-existing-row-guard` now needs a `COUNT(*)` on the guarded table |
| **`quote-refs-typed`** / **`quote-refs-list-unused`** | *Run 5.* step-4 INSERTs with typed `FK_BS` literals, or a `v_quote_refs` list nobody reads |
| **`conf-by-book-no-parent`** | *Run 5.* step-11 rows without `FK_PARENT` |
| **`config-precommit-missing`** / **`curve-precommit-before-array`** | *Run 5.* no `p_check_Val_Curves_precommit`; the curve pre-commit called before the array exists |
| **`quote-refs-unchecked`** / **`exceptions-unchecked`** | the Q-04c / Q-06c CSV the list was generated from is not in `01-evidence/` |
| **`values-missing`** / **`values-invalid`** | *2026-09-24.* SQL with no `03-sql/values.json`; values the renderer refuses (each refusal reported) |
| **`sql-edited-by-hand`** / **`sql-not-rendered`** | *2026-09-24.* a `.sql` file that differs from what `values.json` renders to — a hand edit, or values changed without rendering again; a `.sql` file the renderer did not produce |

**Every file in `03-sql/`**

| Check | Catches |
|---|---|
| **`unresolved-substitution`** | `&&` or a double-brace placeholder left in — run 3 hid its identity constants behind `&&QG6_*` |
| **`rollback-dead-code`** | `IF 1 = 0` — run 3's unreachable undo |
| `define-not-off` (WARN) | an `&` anywhere without `SET DEFINE OFF` — SQL Developer prompts mid-script |

**Findings table** (`02-findings.md`)

| Check | Catches |
|---|---|
| `missing-walk-step` | any walk step (1–14b, incl. 4b, 14a, 14b) with no row |
| `status-vocabulary` | a status outside the canonical eight (`CROSS_TIER_VERIFIED` is the recurring offender) |
| `unstatused-row` / `no-evidence-tags` | rows with no status, or a table with no `[stated:]`/`[confirmed:]` provenance |
| **`decision-tagged-confirmed`** | a person's decision tagged `[confirmed: …]`, which is for query results |

**Cross-artifact**

| Check | Catches |
|---|---|
| `no-preflight` | no visibility-preflight CSV — hard rule 8 |
| `evidence-missing` | a query cited in the findings with no CSV behind it |
| `no-approved-instruments` (WARN) | no `APPROVED_INSTRUMENTS:` line in `00-inputs.md` |
| **`verify-script-missing`** / **`verify-no-auth-check`** | config SQL with no `*-verify.sql`, or one that does not check the auth code (V1) |
| **`rollback-script-missing`** | config SQL with no runnable `*-rollback.sql` |
| **`verify-placebo`** / **`verify-incomplete`** | *Run 4.* a verify query that cannot fail (`WHERE 1=0`, `0.44 <> 0.44`); a verify script without the schema-qualified auth-code read, the two GBO comparisons, or the identity check |
| **`decisions-log-missing`** | SQL for decided steps (6, 11, 12, 14a) but no `00-decisions.md` |
| `sql-with-open-sme-decision` | an INSERT for a step still `SME_DECISION_REQUIRED` — **per step**, so steps 1–5 may be emitted while gate 0c is open |
| `unmarked-sql-pending-evidence` | `EVIDENCE_REQUIRED` rows with SQL that isn't marked as a draft |
| `ready-step-without-sql` | a step statused `PROPOSED`/`DERIVED` with no INSERT |

**Inputs it reads from `00-inputs.md`** (`NAME: value`, one per line): `APPROVED_INSTRUMENTS`,
`BRANCH_PK`, `SOURCE_FRONT`, `DUMMY_BOOK_LABEL`, `TARGET_AUTH_CODE`, `QUOTE_REF_COLUMN`. **And two
evidence files:** `01-evidence/Q-04c-…-gbo.csv` and `Q-06c-….csv`, which steps 4 and 7 must equal (a
missing one is a FAIL). **And `03-sql/values.json`**, which it renders itself to compare with the files.

### Tests

```bash
python3 scripts/tests/test_validate_run_output.py
```

Builds a complete **fixture** run folder (inputs, decisions, findings, evidence, `values.json`) and
**renders its SQL with `render_sql.py`**, exactly as a run does — it must render four files and validate
clean. Then, 101 checks in three groups:

1. **The renderer** — each bad `values.json` (or evidence file) is refused with the code written for it,
   and nothing is written; a DRAFT, a 14a-all-present run and a core-held run render as designed.
2. **The rendered SQL** — ASCII, no placeholder left, and a structural PL/SQL lint (blocks, `IF`/`LOOP`
   pairs, parentheses, quotes, declarations before subprograms, no procedure inside an INSERT). The lint
   is itself tested on broken samples.
3. **The validator** — each hand edit trips `sql-edited-by-hand` **and** the specific check for the
   defect it introduces, so the checks still stand behind the renderer.

The fixtures are written to `scripts/tests/fixtures/` — **generated on every run and git-ignored**.
**Run it after changing any template, the renderer or a check.** There is no Oracle here: the
rehearsal file is where compilation and constraints are first proved against the real database.

### Deferred-verification runs are handled deliberately

`EVIDENCE_REQUIRED` rows alongside **draft-marked** SQL are the *designed* state of a
deferred-verification run, so that combination reports `INFO`, not a warning — otherwise the validator
would cry wolf on every legitimate run of the mode the charter recommends. **Unmarked** SQL with
`EVIDENCE_REQUIRED` rows is a FAIL, and an open `SME_DECISION_REQUIRED` is always a FAIL.

### What it does not do

It is a linter, not a reviewer. It cannot tell whether a **value** is right, whether a join points at
the correct table, or whether the walk is complete for a new schema — those need the metamodel
(gate 0g), the evidence trail, and a human. It catches the mechanical failures so that review attention
goes to the ones that need judgement.

It also parses SQL by pattern, not by grammar. A check that cannot be made reliable is a WARN with its
reason stated, never a silent pass.

### Maintaining it

The constants at the top — the canonical statuses, the walk steps, the INSERT order, the identity
constants, the committing procedures — **are the repo's facts expressed as code.** When the walk changes,
change them here too, or the validator will quietly enforce last month's design. Allowed Errors entering
the walk as step 12 is the precedent: several documents were not updated for weeks.

---

## `set_up_book_labels.py` `[2026-09-30, ADR 0009]`

```bash
python3 scripts/set_up_book_labels.py runs/NY_SCH/tier2-pre/books/
```

Reads the book folder (`00-books.csv`, `book-labels.json`, `00-decisions.md`, `01-evidence/Q-10f…`,
`Q-10c-dummy-book-target.csv`, `Q-10e…`), writes `books-register.csv`, `book-labels-report.md` and — only when
labels are missing — `book-labels-PROPOSAL.sql`. Exit `0` complete · `1` refused · `2` bad invocation · `4`
labels to create. The procedure and every refusal code: [`skills/set-up-book-labels/SKILL.md`](../skills/set-up-book-labels/SKILL.md).

`[2026-10-08]` **`build_fe_jobs.py` — several instruments, Initial Accounting, Unix package.** `instrument` may be a
list: each instrument built into `out/parts/<instrument>/` knowing the others are built, then merged (one set of
outputs, shared jobs once). `initial_accounting.group` (`2409.65`): the reference's Initial Accounting job per
instrument → its `db.conf` core line, the FE waits re-wired, `out/acc-handoff.json` for `box-acc-jobs-agent`.
`OrderMethod` never copied (time zone). `out/unix/job_unix.sh` via `unix_package.py` (`unix.*` inputs).

`[2026-10-09]` **`build_fe_jobs.py`** — `books-excluded.csv` (no job for those books; since 2026-10-27 read from `runs/<BRANCH>/branch/books/` unless `target.books_excluded` or a file beside the register overrides it — `excluded-books-env-override` when they differ; an older run's path that no longer exists finds the branch's; `excluded-book-unknown`; since 2026-10-20 any of their jobs or labels found in `out/` after the build → `excluded-book-built`);
old-named per-book jobs of other reference books matched by label + group to the template book's step; `DROP-REVIEW`;
GBO look-alikes by group (constants from `J-E4b-*.csv`, via `explain_job.lookalikes`); `template_book` per
instrument in a one-instrument run; the full Unix package. **`explain_job.py --target <env>`** prints the target's
look-alikes of each job.


---

## `db_relay.py` + `relay_ask.py` — the DB relay `[2026-10-28, ADR 0021 — proposed]`

**Nothing to install.** On the PC that reaches the database: Python 3.9+ (standard library only), git with push access
to this repo, SQL\*Plus 12.2+ on the PATH (or `--sqlplus <path to sqlplus.exe>`). Run it in **a clone of its own** —
it checks out the agent's branches and commits there. Step by step: `runs/NY_SCH/tier2-dev/relay-test/README.md`.

| Operator (PC) | What |
|---|---|
| `python scripts/db_relay.py --save-passwords tier2-dev` | once: each account's password, checked on the database, then kept in Windows Credential Manager (`box-db-relay:<alias>:<account>`) |
| `python scripts/db_relay.py --watch --branches "devin/*" [--review]` | while the agents run: a watched branch moved → pull, run its new requests, push the CSVs and logs |
| `--once` · `--check ENV` · `--forget ENV` | run this checkout's pending requests (no git) · test each account · remove the stored passwords |

| Agent (Devin) | What |
|---|---|
| `python3 scripts/relay_ask.py <run> --env tier2-dev SYSTEM:NAME=FILE …` | one batch: guard + route checks (exit 2, nothing pushed), push, wait, print each answer; exit 0 all ok · 1 one refused / failed · 3 no answer (manual mode) |

**Request** (written by `relay_ask.py`): `<run>/relay/<NNN>-<NAME>.sql`, first line
`-- relay: env=tier2-dev system=BOX_ACC out=01-evidence/<NAME>.csv`, then one statement with every value filled in.
`system`: `GBO` (`pgtadmin`), `DEVENG`, `BOX_ACC`, `BOX_FE`, `BOX_SYS`, `BOX_STC`. Done when `<NNN>-<NAME>.log.json`
exists.
