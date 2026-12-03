# Readability review: brief for the agents that APPLY the findings

You apply one slice of the readability review to the code. Read this whole brief first, then `BRIEF.md` (same
folder: the goal and the "output must not change" rules the reviewers worked under), then your slice's findings
file (`A.md` ... `H.md`). Also read `AGENTS.md` at the repository root.

Repository: `C:\Users\Joao Matos\Documents\fm-gold-miners`. Python: `.venv\Scripts\python.exe` in that folder.
Scratch folder (tools): `C:\Users\JOAOMA~1\AppData\Local\Temp\claude\8da69fe46b51828e\9542591b-8a50-430b-8ce4-d35bbc1b87a5\scratchpad\snap`
(called SNAP below).

## The goal, in one line
Make the code readable by someone with no technical background, **without changing any output**: every printed
number, table, figure and caption of the notebook stays byte-identical, and the app computes the same numbers.

## Decisions the group lead took (apply them; do not reopen them)
1. Layout (core.py split into four notebook cells, folded setup/style cells, Yahoo cell split in three): **already
   done** by the coordinator. Do not change it. The banner lines in `core.py` (`# ----` / `# Data` / `# ----`, same
   for `Strategy` and `Performance measures`) must stay exactly as they are: the notebook split depends on them.
2. New explanatory markdown is allowed, but only the "H" agent adds it. Other slices: no markdown changes.
3. Renames: **yes** for local variables and notebook-only names. In `core.py`, **keep every name that is used
   outside core.py** (in `app.py`, `build_notebook.py`, `tests/`, `morningstar/convert_export.py`): grep before
   renaming anything that is not a local variable. Long-lived constants `MS_SAME`, `MS_TICKERS` keep their names;
   the `SERIES` tuple keeps its shape (comment it instead); `YAHOO_START` alias stays (comment it).
4. Packed one-liners (conditional expressions packed into arguments, lambdas, nested comprehensions, long chains)
   become plain named steps: **yes, all**, as long as the same operations run in the same order.
5. New helper functions: **none**, except `_allowed_miners` in `backtest`, which the coordinator does. Long
   functions get numbered step comments (`# Step 1: ...`) instead of being split.
6. Dead code: **delete** what the review found unused, but only after you prove it (grep across `core.py`,
   `app.py`, `build_notebook.py`, `tests/`, `morningstar/`; or a tiny offline snippet for "this line does nothing").
7. `select_top_n` and `eligible_at` stay, labelled as the readable reference versions of the rules (the tests
   check the fast code in `backtest` against the original versions of these rules kept in `tests/test_core.py`).
8. Order: tables/constants go above the functions that use them (e.g. `METRIC_NAMES`, `EXTRA_NAMES`); a helper
   goes above its first use (e.g. `_split_adjust`). Notebook helpers defined in result cells (`from_date`,
   `choice`, `design_view`) stay where they are.
9. **Skip** every `arithmetic`-risk proposal (G-52, D-11) and anything else that changes the order or kind of
   arithmetic. When in doubt, leave the arithmetic line as it is and add a comment instead.

## Rules while you work
- Edit **only your scope** (given in your task). Other agents edit other parts of the repository at the same
  time or after you. Never run git commands that change anything (no commit, stash, checkout, reset, restore).
  Do not run `build_notebook.py` in the repository and do not execute the repository's notebook.
- Strings that reach the output (print text, table headers and labels, captions, titles, legend names, dictionary
  keys that become labels) **must not change**, not even a space.
- Treat the review as a guide, not gospel: check each claim in the code before applying it. If a proposal is wrong,
  unclear or would change output, skip it and say why in your report.
- Comments and docstrings: plain English, British spelling, short sentences, **accurate**. Read the code before
  describing it; never invent a fact (a date, a reason, a source) that is not in the code, its comments,
  `ASSUMPTIONS.md`, `PROJECT_STATE.md` or `notes/`. When you rewrite an existing comment, keep every fact it holds
  (decision dates, sources, units, test references). Don't comment the obvious. Lines at most 120 characters.
- Keep each function's first docstring line a one-sentence summary a non-programmer understands.

## Proof (mandatory)
Run the verifier often (after every 10-15 edits, so a problem is easy to find) and at the end. It builds the
notebook in its own folder from your files, replays the recorded downloads and compares every output:

    .venv\Scripts\python.exe SNAP\verify.py --name <your slice letter> <the extra option given in your task>

It must end with `MARKDOWN: unchanged` (H agent: only the intended additions) and `OUTPUTS: IDENTICAL`. If it
reports a difference, undo or fix the edit that caused it before going on. A run takes about a minute.
Core-track agents (editing `core.py`) also run:

    .venv\Scripts\python.exe -m pytest -q tests/test_core.py -k "not notebook_contains_current_core"

and every test must pass.

## Report (your final reply, at most 30 lines)
- Applied: the finding IDs (ranges are fine).
- Skipped: each ID with a one-line reason.
- Anything extra you changed, and anything you noticed outside your scope.
- The last lines of the final verifier run, and the pytest result if you ran it.
