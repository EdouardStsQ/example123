# Skills

A skill is one narrow, testable capability — e.g. "create a legal entity in BOX", "map a chart of accounts", "validate static data completeness". An agent composes skills; a skill never calls another skill.

## Convention

```
skills/<skill-name>/
  SKILL.md       # what it does, inputs, outputs, preconditions, failure modes
```

Skills live at this repo's **top level**, as a sibling of `agents/` — never nested inside one agent's
folder (e.g. not `agents/branch-config-agent/skills/…`), even for a skill mostly associated with one
agent. This repo's agents can, and do, share skills — `sigom-box-fe-configs-agent` already calls
`branch-config-agent`'s `mine-fe-branch-config` and `propose-branch-config` (see its AGENT.md's "Skills
it may call") — and a skill nested under one agent's folder would misstate that from the start.

**Where scripts for a skill *built in this repo* go.** In a top-level **`scripts/`** folder, a sibling of
`skills/` — not nested inside the skill's own folder. The `SKILL.md` names its script and the exact CLI
invocation under a "How to run" section rather than owning a private copy. The first real one
`[2026-09-28]`: [`resolve-fe-config-prechecks`](resolve-fe-config-prechecks/SKILL.md), called by
`sigom-box-fe-configs-agent`, runs `scripts/render_sql.py --precheck`. That script is shared with the
agent's config rendering on purpose — the pre-steps and the config gate must read the same values, so
one script serves both; a second copy would drift. The second `[2026-09-30]`:
[`set-up-book-labels`](set-up-book-labels/SKILL.md) (`scripts/set_up_book_labels.py`), called by the FE agent and
read by the batch-jobs agent. Its SQL template lives in the skill's own `templates/` folder, because only
its script uses it. The third `[2026-10-02]`: [`find-box-jobs`](find-box-jobs/SKILL.md) (`scripts/find_jobs.py`,
`scripts/parse_job_confs.py`), shared by `box-batch-jobs-agent` and `box-fe-jobs-agent`. The fourth `[2026-10-06]`:
[`explain-box-job`](explain-box-job/SKILL.md) (`scripts/explain_job.py`), "what does job X do?" from files — used by
`box-fe-jobs-agent` mid-run and optional for `box-batch-jobs-agent` EXPLAIN `overview`. The fifth `[2026-10-09]`:
[`box-fe-technical-test`](box-fe-technical-test/SKILL.md) (`scripts/fe_tech_test.py`, folder via `scripts/new_run.py`),
the FE technical test pack of one instrument in DEV. The sixth and seventh `[2026-10-09, basics]`:
[`box-fe-y-test`](box-fe-y-test/SKILL.md) and [`box-fe-parallel-test`](box-fe-parallel-test/SKILL.md), one script
(`scripts/fe_reconcile.py`) and one field map (`docs/reference/gbo-box-fe-field-map.csv`) - GBO vs BOX for a few trades,
then for the whole branch day after day. The eighth `[2026-10-28, proposed — ADR 0021]`:
[`run-db-queries`](run-db-queries/SKILL.md) (`scripts/relay_ask.py`, `scripts/db_relay.py`) — an agent's read-only
queries through the operator's PC (relay mode) or by hand (manual mode); no agent uses it until the operator approves.

**Where scripts for an *externally-built* agent's skills go.** They don't — `branch-config-agent` (see
`agents/branch-config-agent/AGENT.md`) is real, already-built code living entirely in its own repo,
`plugins/agent-plugins/branch-config-agent/{skills,scripts}/` (`scripts/` a sibling of `skills/` *there*,
at that repo's own root — the precedent the rule above generalizes from). Nothing from that repo is
copied here. This repo only references those skills by name — in an `AGENT.md`'s "Skills it may call"
table, or in a doc like `agent-architecture.md` — never duplicates their code or holds a second
`SKILL.md` for them. If one of them is ever brought into this repo instead (rather than called
externally), that's a deliberate migration to flag and document as such, not a quiet copy.

This only works cleanly because a skill here has exactly one script. If a skill is genuinely meant to be
reusable with a materially different implementation per caller, that's the case for nesting a `scripts/`
under the skill's own folder instead of the shared top-level one — flag it explicitly when that's true
rather than assuming the default.

**ALM jobs** `[2026-12-09]`: [`box-alm-jobs`](box-alm-jobs/SKILL.md) (`scripts/build_alm_jobs.py`) — a
separate skill run after `box-fe-jobs-agent`, so the FE workflow is not touched (it only reads the FE run): the
branch's ALM update jobs and flag job, with Tier 1's alerts and the branch's own recipients.

**Check meshes** `[2026-12-10]`: [`box-check-jobs`](box-check-jobs/SKILL.md) (`scripts/build_check_jobs.py`) — the
branch's financial check and ACC check folders and the CSA log report jobs, after `box-alm-jobs`; the questions
they need are asked in each run's report until answered.

## Rules

- Name skills as verbs: `create-legal-entity`, not `entity-creation-stuff`.
- `SKILL.md` must state what happens on failure — retry, abort, or escalate to a human. "Undefined" is not acceptable.
- No real entity/counterparty/portfolio names in examples — use `ENTITY_A`, `CPTY_X`.
- Every skill needs at least one case in `evals/cases/`.

See `example-create-legal-entity/` for the template.
