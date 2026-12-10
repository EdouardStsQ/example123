# Case: build a branch's check meshes after its FE / ACC / ALM jobs

Covers: box-check-jobs (`scripts/build_check_jobs.py`)
Type: happy path + failure paths

Mechanically covered by `scripts/tests/test_build_check_jobs.py`.

## Given

Tier 1 financial check and ACC check folders (Madrid ES + SLB LB barriers, a legacy-named SLB depos check, the shared
CSA report and statistics jobs, tactic scripts); the target's FE / ACC / ALM runs (two books; products depos, IRS, CCS).

## When

`build_check_jobs.py <run>` for `financialcheck` (CSA names not given yet), again with every CSA answer, and for
`acccheck`.

## Then

- One barrier per product the target runs (the legacy one by `renames`), waiting every target book's step (D06 / D07 /
  D09, depos MTM D08); Madrid's, a product the target does not run, the tactic scripts: not built (listed).
- Without the CSA names: the CSA jobs not built and every CSA question (names, times, recipients, relay, calendar, FX
  option check, BPM owner) in the report's *Open questions*, exit 4. With them: the batch report waits the target's ALM
  flag, the online at the target's times, statistics `SKIP`ped, the registration lines proposed, exit 0.
- Refused: a target name equal to a Tier 1 job (`name-clash`), a legacy check without its name (`name-unmapped`),
  `CreatedBy` missing, a frozen run.
