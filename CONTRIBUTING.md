# Working in this repository

## Branches

- Each phase has its own branch, created from `develop` when the phase starts and named `phase-<step>-<topic>`, for example `phase-5-experiments`.
- When a phase is finished and checked, merge it into `develop`.
- Merge `develop` into `main` at the end of a step, and tag that commit, for example `step-4`.

## Commits

- One commit per completed phase, pushed after each step, with its real date and author.
- Start the message with the step, for example `Step 4: add fog node model`.

## Files

- Keep every version of a document (`_v1`, `_v2`) and update the table in `CHANGELOG.md`.
- Do not delete a file that is no longer needed. Move it to a `deleted/` folder.
- Do not add publishers' PDFs, raw traces, passwords or keys.

## Experiments

- Fix and record the random seed of every run, and save results after each run.
- Report every outcome, including those where the proposed method loses.
