# BrawlFish Development Protocol

This document is the operating contract for contributors and coding agents working on BrawlFish.

## Required workflow

For every non-trivial change, follow this sequence:

1. **Inspect** — read the current branch, relevant files, tests, data schemas, and recent commits. Never rely on a remembered snapshot when the repository can be checked.
2. **Plan** — state the concrete defect or user outcome, affected files, risks, and acceptance tests.
3. **Implement** — make the smallest coherent change. Keep experimental work on a feature branch.
4. **Test** — run focused tests first, then the complete relevant suite. Add regression tests for every fixed defect.
5. **Review** — inspect the final diff for accidental data changes, unsafe defaults, false claims, and missing error handling.
6. **Commit** — use a descriptive commit message. Keep unrelated changes separate.
7. **Report** — give the branch, commit SHA, changed behavior, exact test results, and remaining blockers.

## Branch and release discipline

- Do not push experimental engine work directly to `main`.
- Do not merge a feature branch or pull request into `main` without explicit user approval.
- Check the target branch and current HEAD before every repository write.
- Do not overwrite user changes or silently rewrite project history.
- Keep fixes and feature work in reviewable commits.

## Data and model integrity

- Never fabricate match results, pick rates, win rates, tournament results, source citations, or model coefficients.
- Keep verified observations, provisional observations, and expert hypotheses explicitly distinct.
- Preserve source URL, retrieval time, patch/season, mode, map, rank, region, and confidence where applicable.
- A record being syntactically valid does not make it verified evidence.
- Never translate BrawlFish evidence labels into Astra coefficients without a validated, documented transformation.
- Never expose win probabilities until calibration has independent holdout validation.
- Missing evidence must produce an explicit unavailable/insufficient result, not a guessed recommendation.
- Keep user-entered match history separate from verified evidence registries.

## Engineering standards

- Support Python 3.10+ and the repository's declared Node.js runtime.
- Prefer the standard library unless a dependency is justified.
- Validate external JSON at boundaries; reject malformed batches atomically.
- Avoid mutating caller-owned objects during validation or merging.
- Make file writes atomic where practical.
- Add regression tests for bugs and boundary conditions, including malformed, duplicate, non-finite, and missing values.
- Keep CLI commands independently testable and avoid requiring unrelated assets (such as an Astra coefficient database) for data-only commands.

## Required verification

For Python engine changes:

```bash
python -m unittest discover -s tests -v
```

For JavaScript changes:

```bash
npm test
```

For changes affecting both runtimes, both suites must pass. A test is only considered passed when its completed local or CI result is observed. A queued or running workflow is not a pass.

## Reporting format

Every development update should include:

- branch and commit SHA;
- concise summary of behavior changed;
- tests run and exact pass/fail status;
- known limitations and next concrete task.

Do not describe the engine as production-ready while required evidence, coefficients, or independent calibration remain missing.
