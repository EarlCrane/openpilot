#!/usr/bin/env python3
"""Pick the files PR checks should lint and test, from the list of changed files.

Reads changed paths (one per line) on stdin. Writes lint.txt (changed .py files
that still exist) and tests.txt (test files to run), one path per line, and prints
both lists.

A test is picked when it changed, or when it is named after a changed module
(tests/test_<module>.py) or after the module's package (tests/test_<package>.py).
"""
import sys
from pathlib import Path

SKIP_PARTS = {"c_generated_code", "generated", "third_party", "tinygrad_repo"}


def main() -> None:
  changed = [Path(line.strip()) for line in sys.stdin if line.strip()]
  lint: list[str] = []
  tests: list[str] = []

  def add_test(p: Path) -> None:
    s = p.as_posix()
    if p.is_file() and s not in tests:
      tests.append(s)

  for p in changed:
    if p.suffix != ".py" or not p.is_file() or SKIP_PARTS & set(p.parts):
      continue
    lint.append(p.as_posix())
    if p.name.startswith("test_"):
      add_test(p)
      continue
    d = p.parent
    for cand in (d / "tests" / f"test_{p.stem}.py", d / f"test_{p.stem}.py",
                 d / "tests" / f"test_{d.name}.py", d.parent / "tests" / f"test_{p.stem}.py"):
      add_test(cand)

  Path("lint.txt").write_text("".join(f + "\n" for f in lint))
  Path("tests.txt").write_text("".join(f + "\n" for f in tests))
  print("Lint:", *lint or ["(none)"], sep="\n  ")
  print("Tests:", *tests or ["(none)"], sep="\n  ")


if __name__ == "__main__":
  main()
