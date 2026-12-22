---
description: Run tests and evals, then explain any change in the numbers
---
1. Run `pytest -q`, then `python -m evals.run --extractor rules`.
2. Compare with the table in `docs/EVALS.md`.
3. For every missed or wrong claim, name the case and say whether the extractor,
   the verifier or the expected answer is at fault.
4. Do not edit an expected answer or loosen `verify.py` to improve a score.
