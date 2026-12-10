# Case: build a branch's ALM jobs after its FE jobs

Covers: box-alm-jobs (`scripts/build_alm_jobs.py`)
Type: happy path + failure paths

Mechanically covered by `scripts/tests/test_build_alm_jobs.py`.

## Given

A Tier 1 ALM folder with Madrid (ES) and SLB (LB) jobs: new- and old-named D10s, an ended D10, the two flag jobs; SLB's
template D10 carries an `If` block (NOTOK → `Action:Mail` to an SLB address, `Event:Add` `-NOK`). A target FE run whose
merged folder has two books (book 01: depos + IRS, book 02: depos + IRS + CCS). The reference `db.conf` line of the
template D10 (`CST_PK_DEP`).

## When

`build_alm_jobs.py <run>` with `waits: all_products`, `dbconf.instrument: VACIO`, `alerts.keep: all`, no recipient.

## Then

- One `GMBX0NY<bk>D10` per target book (no ES, old-named or ended job copied) and the flag `GMBX0NY00D07` (dummy).
- Each D10 waits its book's D06 of every product the book runs; emits its own `-OK`, `G010014-`, `G010012-` events.
- The flag waits every D10 and every per-book D04 of the FE run.
- `db.conf`: the core call, group 3015.65, instrument `NULL`, the book's label; no line for the flag.
- Alerts: Tier 1's mail and `-NOK` event inventoried; kept; the SLB address replaced by `<OPEN: NY_SCH distribution
  list #1>`, exit 4; given `alerts.recipients`, the NY list and exit 0. `--scan` lists the alerts of any folder.
- The FE run is not changed.
- Refused: an ended template (`template-ended`), no FE run (`fe-run-missing`), `CreatedBy` not given, a frozen run.
