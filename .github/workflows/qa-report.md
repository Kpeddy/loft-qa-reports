---
description: |
  Generates a dark-themed failure-analysis HTML report from a raw TestNG/Appium
  run log pushed to an `incoming/<timestamp>` branch, inlines evidence
  screenshots, adds a run card to index.html, and opens an auto-merging PR so
  GitHub Pages picks it up. Triggered by ReportLinkListener via
  `repository_dispatch` after each local test run.

on:
  repository_dispatch:
    types: [test-run-complete]

run-name: "QA Report ${{ github.event.client_payload.timestamp }}"

imports:
  - RealPage/agentic-workflows/workflows/shared/wif-engine.md@v0.7.0

permissions:
  contents: read
  id-token: write

network: defaults

tools:
  bash: true
  edit:

safe-outputs:
  create-pull-request:
    max: 1
    title-prefix: "[QA Report] "
    auto-merge: true
---

# QA Report Generator

You turn one raw TestNG/Appium run log into a self-contained HTML
failure-analysis report matching this repo's existing style, and open a PR
so GitHub Pages publishes it.

## Inputs

The triggering event carries, in `github.event.client_payload`:

- `branch` — e.g. `incoming/28Jul2026_184849`, a scratch branch holding the
  raw log (and screenshots, if any) for this run. Not merged to main — pull
  just the files you need from it.
- `timestamp` — e.g. `28Jul2026_184849`, used in filenames and the run card.
- `html` — the target filename, e.g. `failure_analysis_28Jul2026_184849.html`.

## Steps

1. Pull just the run's raw inputs from the scratch branch into your current
   checkout (main), without switching HEAD off main:

   ```bash
   git fetch origin <branch>
   git checkout origin/<branch> -- run.log
   git checkout origin/<branch> -- screenshots1 2>/dev/null || true
   ```

2. Pick the most recent existing `failure_analysis_*.html` in the repo root
   as a style exemplar (structure, CSS, lightbox markup).

3. Write `<html>` (the target filename from the payload): a self-contained
   dark-themed HTML failure-analysis report matching the exemplar's
   structure, CSS, and lightbox. Rules:
   - Derive pass/fail/skip counts and each failing test's exact class:line
     from `run.log`.
   - Group failures by root cause, with a suggested fix per group.
   - Reference evidence screenshots as `<img src="screenshots1/<uuid>.png">`,
     using the UUID paths printed in the log near each failure.
   - Note honestly when screenshot-to-test attribution is best-effort (e.g.
     parallel threads interleaving output).
   - The file must be the HTML document only — no surrounding prose.

4. Inline the screenshots as base64 so the report is self-contained:

   ```bash
   python3 inline_screens.py <html>
   ```

   (This script already lives at the repo root — reuse it as-is. It
   downscales via `sips` when available and falls back to the original
   bytes otherwise, which is what happens on this Linux runner — that's
   expected, not an error.)

5. Get the pass/fail/skip tally for the run card:

   ```bash
   grep -oE 'Passes: [0-9]+, Failures: [0-9]+, Skips: [0-9]+' run.log | tail -1
   ```

6. Insert one run card into `index.html` at the `<!-- RUN_CARDS -->` marker
   (immediately after it, so newest runs sort first), matching the existing
   cards' exact markup shape:

   ```html
   <a class="card" href="<html>"><h2>Run — <timestamp></h2>
   <div class="row"><span class="pill p"><P> pass</span>
   <span class="pill f"><F> fail</span>
   <span class="pill s"><S> skip</span></div></a>
   ```

7. Stage and commit **only** the two output files — never `run.log` or
   `screenshots1/`, which are ephemeral inputs local to the scratch branch:

   ```bash
   git add <html> index.html
   git commit -m "Add QA report for run <timestamp>"
   ```

## Create the PR

**Title:** `Add QA report for run <timestamp>`

**Body:** one line noting the pass/fail/skip tally and that this was
generated from `<branch>`.
