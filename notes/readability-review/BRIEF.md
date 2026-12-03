# Readability review of the Colab notebook (FM_backtest.ipynb): shared brief

## Goal
The group lead wants the code in `FM_backtest.ipynb` (the Colab notebook graders will run) to be as readable as
possible **for someone with no technical background** (think: a finance student or grader who has never
programmed), and simplified / optimised where possible, **without changing any result or output in any way**.
Your job is to REVIEW one slice and PROPOSE concrete changes. You do not apply them.

## How the code is organised (read before reviewing)
Repository root: `C:\Users\Joao Matos\Documents\fm-gold-miners`
- `core.py` holds all logic. `build_notebook.py` writes `FM_backtest.ipynb`; it pastes `core.py` **verbatim**
  as one big code cell and adds the presentation cells (tables, figures, text) as strings inside
  `build_notebook.py`.
- `app.py` (Streamlit app) also imports `core.py`, and `tests/test_core.py` / `tests/test_notebook.py` test both.
  So any rename in `core.py` must also update every use in `app.py`, `build_notebook.py` and `tests/`. List
  those use sites (grep for them) for every rename you propose.
- `AGENTS.md` holds the project rules: read it. Especially: no strategy ideas, and don't change the design.
- `scratchpad/review/notebook_view.txt` (in this same folder as this brief) is a text view of the executed
  notebook: every cell's source plus its text output (figures shown as `[figure]`). Use it to see what the
  reader actually sees.

## Hard rule: output must not change
Every printed line, number, table (values, headers, column names, row order, formats, captions), figure (data,
titles, labels, legends, colours), warning and markdown text the notebook shows must stay **identical**, and the
app must compute the same numbers. So:
- Strings that reach the output (print text, table headers, column/row labels, captions, titles, legend names,
  dictionary keys that become labels) are **output**: don't propose changing them, even if the wording could be
  better.
- Don't change any number, default, parameter, sort order, date, rounding or random seed.
- Be careful with floating point: changing the order or kind of arithmetic (e.g. `a*b/c` vs `a*(b/c)`, `sum` of
  a different order, `mean` vs `sum/len`, vectorised vs loop) can change the last digits and sometimes a printed
  value. Flag such proposals as `arithmetic` risk, and prefer not to make them.
- No new features, no behaviour changes, no strategy ideas.
- You MAY propose adding plain-English text (comments, docstrings, and new explanatory markdown before a code
  cell), as long as existing output text is unchanged. Mark new markdown as `adds-text`.

## What to look for (most valuable first)
1. **Plain-English explanation.** Every function, constant table and non-obvious step should say *what it does
   and why*, in everyday words, short sentences, finance terms explained once (e.g. "Sharpe ratio: return per
   unit of risk"; "point-in-time: only information known on that date is used"). Write the actual proposed
   docstring/comment text for each function in your slice: these drafts are a main deliverable.
2. **Names.** Cryptic abbreviations (`fp`, `lp`, `yfs`, `sid`, `rb`, `W`, `dd`, `r`, `x`, `_n` ...) replaced
   with plain words (`first_price`, `share_counts_yahoo`, `drawdown` ...). Local variables are cheap to rename;
   names used outside the slice need the use-site list.
3. **Structure.** Long functions that read better as named steps; deep nesting; clever one-liners (long pandas
   chains, nested comprehensions, lambdas, walrus `:=`, conditional expressions packed into arguments, tricks
   with `attrs`, regex) that a beginner can't follow → plain steps. Only if the operations and their order stay
   the same.
4. **Dead or duplicated code.** Unused functions, parameters, constants, imports, branches that can't happen;
   two places doing the same thing. Prove it's unused with a grep across `core.py`, `app.py`,
   `build_notebook.py` and `tests/`.
5. **Performance**, only where clearly output-identical and simpler too (no speed tricks that cost readability).
6. Anything else that would confuse a non-programmer reading the notebook top to bottom.

Keep the project's existing style: line length about 120, comments in British English, plain sentences.
Comments that are already clear: leave them. Don't propose churn for its own sake: each proposal must make the
code clearly easier to follow.

## Rules for you
- **Read-only.** Do not edit, create or delete any file in the repository. Do not run git commands that change
  anything. Do not execute the notebook, `build_notebook.py` or anything that downloads data.
- You may run tiny offline Python snippets with `C:\Users\Joao Matos\Documents\fm-gold-miners\.venv\Scripts\python.exe`
  to confirm that two expressions give identical results (e.g. with small made-up pandas data). Put any script you
  write in the `scratchpad/review/` folder, not in the repository.
- Stay inside the repository folder and this scratchpad folder; do not look anywhere else on the computer.

## Deliverable
Write your findings to `scratchpad/review/<SLICE-ID>.md` (the slice ID is in your task), in this format:

1. A table, one row per finding:
   `| ID | Where (file:line) | Category | Risk | Now | Proposed | Why it reads better | Why output is unchanged | Also touches |`
   - ID: `<SLICE-ID>-01`, `-02`, ...
   - Category: names / explain / structure / dead-code / duplication / performance / notebook-layout
   - Risk: `text-only` (comments, docstrings, blank lines) / `adds-text` (new markdown) / `rename` /
     `restructure` (same operations, same order) / `arithmetic` (may change last digits: avoid)
   - Now / Proposed: short code snippets (use `<br>` for line breaks inside the table), or a precise description.
   - Also touches: other files whose code must change with it (app.py lines, tests, build_notebook.py), or "none".
2. A section **"Proposed docstrings and comments"**: for each function / table in your slice, the exact
   plain-English text you propose (a reader with no coding background should understand it).
3. A section **"Cross-slice notes"**: anything you noticed outside your slice, or that needs the same change in
   several places.
4. A section **"Decisions for the group"**: anything where there is a real choice (e.g. a rename that changes the
   app's code, splitting a cell).

Then reply to the coordinator with a short summary (at most 25 lines): how many findings by category and risk,
your five most valuable proposals, and any decision the group must take.
