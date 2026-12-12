# AGENTS.md

Instructions for any coding agent (OpenClaw, Claude Code, Codex, Copilot) working in
this repo. Keep this file short. Humans: this is also the checklist for your own PRs.

## What this repo is

- Earl's fork of `xnor-tech/openpilot` (a sunnypilot/openpilot fork), used on his own car.
- `rx-dev` is a **prebuilt** branch: one build commit with device binaries (`*.so` are
  ARM aarch64). Python changes go straight in; do not rebuild, regenerate or delete
  prebuilt files, models, `compile_commands.json` or anything under `*/c_generated_code/`.
- `rx-dev-src` is the source branch behind `rx-dev`. It shares no history with `rx-dev`,
  so never merge or rebase one onto the other.
- Other branches (`master`, `rx`, `rx-master`, `xnor*`, `tesla-unity`) mirror upstream.
  Read them, never commit to them.

## The loop

1. Work starts from a GitHub issue with acceptance criteria. No issue, no work.
2. Branch from `rx-dev`, named `fix/short-name` or `feat/short-name`. One issue per branch.
   Use `git worktree` when running more than one agent at once.
3. Open a **draft** PR into `rx-dev`. First line of the body: `Closes #<issue>`.
4. The `PR checks` workflow must pass. If it fails, fix it before asking for review.
5. Earl reviews and squash-merges. Agents never merge, approve or force-push `rx-dev`.

## Testing (runs on a normal x86 Linux or Mac, no comma device)

```bash
python3.12 -m venv .venv && . .venv/bin/activate
pip install numpy "pycapnp==2.1.0" pycryptodome tqdm pytest ruff
export PYTHONPATH=$PWD            # ./opendbc and ./msgq are symlinks into *_repo/
ruff check <changed .py files>
python -m pytest -q <test files>  # e.g. openpilot/selfdrive/selfdrived/tests/test_personality.py
```

- Every behavior change comes with a unit test in the nearest `tests/` folder, named
  `test_<module>.py` or `test_<package>.py` (CI finds tests by those names).
- Tests must run without device binaries: mock `Params`, messaging and CAN I/O.
  Many existing test folders import compiled code and will not run off-device; don't
  "fix" that, just keep your new tests pure Python.
- Style is enforced by ruff with the repo's settings: 2-space indent, 160-char lines.

## Safety rules (this code drives a car)

- Never weaken a safety check, limit, rate limiter, driver-override or disengage path.
  Anything under `opendbc_repo/opendbc/safety`, `panda/`, a car's `carcontroller.py`,
  or longitudinal/lateral limits needs Earl's explicit review: label the PR `me`.
- Keep diffs small and focused. No drive-by refactors or formatting of untouched code.
- Driving fixes need evidence from a real drive before merge; say in the PR what Earl
  should check on the road.

## Done means

- Tests added or updated and passing locally, `PR checks` green.
- PR description has **Before:**, **After:**, a one-line **How**, and how to verify it.
- Commit messages say what AI tool helped, per `docs/AI_POLICY.md`:
  `Assisted-by: Claude` (or the tool you are).

## Labels

- `agent:local`: small, well-specified work for the local models (M4 / Colossus) overnight.
- `agent:cloud`: needs a strong cloud model (Claude, Codex, Copilot).
- `me`: Earl does it or must review it closely.
- A local agent whose PR fails checks twice relabels the issue `agent:cloud` and stops.

## Note on syncing

`rx-dev` is replaced by a fresh prebuilt commit when upstream publishes a build. Syncing
the fork can drop this file and `.github/`; re-apply them from the last merged PR.
