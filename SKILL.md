---
name: illustrated-prd
description: Turn a PRD into a single-file offline HTML page with a left rail of acceptance scenarios and pages, a center high-fidelity interactive prototype (Seakoi Design visuals by default), and a right cloud-doc-style PRD/spec pane that guides each scenario step by step. Scenarios are executable acceptance walkthroughs (baseline reset, preconditions, element hints, progress) tied to acceptance criteria; the full spec JSON is embedded for coding agents, plus bidirectional anchors and annotation mode. It also tracks PRD versions (v1.0, v1.1, …) when a new PRD builds on a prior one — a top-left version switcher lists each version's per-feature changes and switches the prototype to that version's UI state. Version changes are highlighted across rail, prototype banner and spec pane. Use when writing or clarifying a PRD, when the user asks for an illustrated PRD, a PRD with prototype, Seakoi-styled prototype, 图文 PRD, 带原型的 PRD, 验收场景原型, Seakoi 原型, 版本管理, 版本切换, PRD 版本时间线, or a spec page that developers' coding agents can read.
license: Apache-2.0
compatibility: Requires python3 (stdlib only) for the checker. Output HTML is fully offline. Optional browser/screenshot tooling for visual self-check.
metadata:
  version: "0.3.8"
---

# Illustrated PRD

Turn a PRD into **one offline HTML file** with three columns: a left rail of **acceptance scenarios** and pages, a center high-fidelity clickable prototype, and a right cloud-doc-style PRD/spec pane. Click a scenario → the right pane walks you through it step by step while the prototype highlights where to click; humans use it in clarification meetings, developers' coding agents read the embedded structured spec. One artifact, two readers, one source of truth.

## When to use

- Writing or clarifying a PRD where readers need to *see* the UI and *walk* the acceptance flows, not just read about them.
- The user asks for an illustrated PRD, a PRD with prototype, 图文 PRD, 带原型的 PRD, 验收场景原型, or a spec page that coding agents can read.
- Handing requirements to a development-side coding agent that benefits from a high-fidelity visual reference **and** machine-readable requirements.

## When NOT to use — hard boundaries

The output is a **clarification artifact**. It is NOT:

1. **Production code.** Prototype interactions and the scenario engine are illustrative front-end scaffolding, never engineering code to ship.
2. **A final visual design.** This is "clarification-grade high fidelity". Design sign-off still goes through the team's own design toolchain.
3. **Acceptance evidence.** Acceptance is judged against the PRD's acceptance criteria, not against the prototype.

Also out of scope: whole-site single files (see Scope discipline), backend/API design, inventing requirements the PRD does not state.

## Input

Any text PRD: Markdown, plain text, or cloud-doc export. If there is no PRD text yet, first distill a requirement list from the conversation and **get the user's confirmation** before generating anything. Never guess requirements.

## Pipeline (S1–S6)

| Step | Action | Gate / output |
|---|---|---|
| S1 | **Lock scope.** Read the PRD text; confirm the single target page or flow for this run. Ask whether this PRD builds on a prior version of the same artifact and where that artifact is; if so plan `versions[]` and version-tag the UI. No PRD text → distill a requirement list, confirm with user first. | Scope confirmed. One page/flow per file; version lineage known. |
| S2 | **Build `spec.json`** — the single source of truth, in this order: `requirements` (R-xxx) + `acceptance_criteria` (AC-xxx) → `pages` (navigation units, new/mod/old) → `scenarios` (S-xx, walkthrough steps derived from the ACs) → `versions` (vX.Y timeline, per-version `changes`; only when it builds on a prior version) → `interactions` (IX-xxx), `roles` (optional), `open_questions` (Q-xxx), `meta`, `tokens`. Structure: `assets/spec.schema.json`; semantics: `references/output-contract.md` §4. Ambiguities go to `open_questions`; ACs that cannot be walked in a prototype get `manual_only: true` — never invent interactions. | Valid spec.json; every AC covered by a scenario or manual_only. |
| S3 | **Generate the HTML from the template.** Copy `assets/template.html`, fill its placeholders and SLOTs (contract §1.1): prototype page blocks, doc sections, outline, product JS, embedded JSON. The engine renders the rail, state switcher, scenario guide and page notes from the JSON — do not fill those containers. Template-first filling — do not redraw the shell freehand. Doc pane format: `references/prd-format.md`. **Do-not-touch zones:** content between the sync markers (`tokens:begin/end`, `@@sync:style@@`, `@@sync:engine@@`), the pre-filled `agent-guide` section, and every engine-rendered container; only the brand tokens block may change (variable names unchanged, contract §9). | One self-contained HTML; embedded JSON deep-equal to spec.json; product JS fulfils contract §5.7; `python3 scripts/sync_assets.py --check --golden <output.html>` shows `style` and `engine` identical to the template (default-brand output: all three blocks identical). |
| S4 | **Run the checker.** `python3 scripts/check_prd_proto.py <output.html> --spec <spec.json>`. Fix every E-level failure and rerun. | **exit 0 required before delivery.** |
| S5 | **Optional visual self-check.** If the host has browser/screenshot tooling: render, screenshot, verify three-column layout, no overflow, anchors and annotation mode work; **walk at least one starred scenario end to end** (hints land on visible elements, progress advances, completion shows, restart replays cleanly). With more than one version, also switch a version and check that the rail hides items outside the active version, the prototype banner, and the doc version-history plus requirement-card highlights. No tooling → skip gracefully and say so in the delivery report. | Screenshot evidence or an explicit "skipped: no browser tooling". |
| S6 | **Deliver.** Save the HTML (optionally the spec.json sidecar). Report: file path(s), checker result line, open questions that need the user's answer. Delivery channel is the host's business — this skill binds to no platform. | Files on disk + report. |

**Repository maintenance (any edit to `assets/template.html`, the engine or the checker):** run `python3 scripts/sync_assets.py --check` (template ↔ golden, three blocks byte-identical) and `python3 scripts/fixtures/run_fixtures.py` (checker fixtures must stay green: `FIXTURES OK 13/13`). Never release with either red — the checker's own regressions are invisible from a single artifact run.

## Output contract (summary)

The frozen, authoritative contract is `references/output-contract.md`. In brief:

- **Layout**: CSS grid `var(--rail-w) / minmax(0,1fr) / minmax(320px,380px)`; three independently scrolling columns; below 900px it degrades to Scenarios/Prototype/Doc tabs.
- **Default visual spec — Seakoi Design**: prototypes follow the company's Seakoi Design system; `references/seakoi-design.md` is the visual authority (colors/typography/radius/shadow/component looks) and `assets/tokens.css` holds its 24-variable default token set, mirrored verbatim in the template `:root` block. Component appearance (button / input / select / table / card / tag / badge / empty / alert) reproduces antd shapes with static CSS + Seakoi tokens — **no React/antd libraries**. Swap brands by replacing the tokens block only (variable names unchanged).
- **Scenario engine** (template-built): clicking a rail scenario resets the demo baseline (`prd:reset`), applies preconditions, navigates to the start page, then guides step by step — the next element gets a green hint outline, the right pane shows goal + checklist + progress, helper buttons (time travel, autofill…) are labelled "demo only", completion celebrates and offers restart. Steps tie to acceptance criteria via `ac_refs`: **acceptance scenarios are interactive ACs**.
- **Pages & roles**: `pages[]` are prototype navigation units with new/mod/old change badges and entry paths (delta-PRD support); `old` pages are explicitly out of scope (rail click toasts). Optional `roles[]` render identity chips; role-variant blocks switch with the active role.
- **Version diff visualization**: with more than one `versions[]` entry, the top-left switcher drives a version banner above the prototype (active label, date, summary), the doc pane opens with a version history right after `meta` (active version block highlighted, a "this version's changes" block on top), and rail items outside the active version are hidden entirely (a v1.0 snapshot never shows v1.1 entries); items first introduced by the active version get a red new dot, and requirement cards touched by that version's `changes[].req_refs` carry a red "new/changed in this version" badge. `pages[]` / `scenarios[]` may declare an optional `versions` array to limit where they apply (omitted = all versions).
- **Layout controls & spec export**: the right doc pane resizes by dragging `#doc-splitter` (clamped 320–720px); `#toggle-rail` / `#toggle-doc` collapse either side; a 文档 / Spec tab switches the right pane to the pretty-printed spec JSON (same source as the embedded `#prd-spec`, all versions, not version-gated) so a coding Agent can read it; `#export-spec` downloads `spec.json`. All engine-rendered — the generator adds no code.
- **Three-view doc pane**: the right pane tabs between 文档 / Spec / JSON — Spec renders a readable, feature-by-feature specification (one section per R-xxx: description, rules, states, anchors, linked interactions, acceptance criteria incl. manual-only flags, plus scenarios and open questions), built by the engine from the embedded spec; JSON shows the raw pretty-printed spec. Both show full history (not version-gated); export unchanged.
- **Bidirectional anchors**: doc cards `data-doc-id="R-003"` ↔ prototype elements `data-spec-id="R-003"` (across pages; jumps auto-switch page/state/role). **Annotation mode** overlays requirement-ID badges and clicking an element jumps to its doc card — built for clarification meetings on a projector.
- **Machine-readable layer**: the full spec.json is embedded as `<script type="application/json" id="prd-spec">`, plus a file-header comment and a pre-filled bilingual reading guide. Text agents parse the JSON; vision models read screenshots. Both channels point at the same fact source.
- **Illustrative-data discipline**: every fake datum is covered by a visible "示意数据 / Illustrative data" badge and `data_policy: "illustrative"`. No real API paths, table names, or internal domains anywhere.
- **Fully offline**: all CSS/JS inline, system fonts, inline SVG/data URIs, zero external requests. Double-click to open; hand it to any agent or any static host.

## Checker

```bash
python3 scripts/check_prd_proto.py output.html --spec spec.json
```

- exit **0** → `PRD-PROTO OK requirements=N interactions=M scenarios=S pages=P warnings=K` → deliverable.
- exit **1** → E-level violations listed per rule: E1 structure/fact source, E2 requirement coverage, E3 orphan anchors, E4 interactions without spec entries, E5 illustrative-data discipline, E6 offline single file, **E7 scenario/page integrity, E8 step reachability (selectors hit markup; every action step has a literal `prdStepDone` hook; helper keys handled), E9 scenario↔AC coverage (every AC walked or `manual_only`), E10 version integrity (ordered timeline, base chain, per-version changes, `data-version` tags, and page/scenario `versions` refs), E11 layout skeleton (splitter is a direct child of `.layout`; doc tabs/outline/body/spec view live inside `#doc-pane`), E12 doc structure (unique section ids, outline correspondence, `agent-guide` present, section-count floor), E13 version refs (any `requirements[].versions` resolves; ≥2 versions still carry `data-version` markers), E15 token parity (artifact `:root` matches `assets/tokens.css`)**. Fix and rerun; never deliver red.
- exit **2** → usage/file error. Warnings (W1: missing 0-tldr or acceptance; W2: delta-mode sanity; W3: missing `prd:reset` / `applyRailVersionState` / `PRD_ENGINE_VERSION` engine traces) do not block but should be fixed. E14 is folded into W3 and is not reported separately.
- `--json` for a machine-readable report.

## Discipline

- **Single source of truth**: spec.json first; all panes and the engine derive from it; embedded JSON and sidecar must be deep-equal.
- **No invented requirements or interactions**: unclear PRD points go to `open_questions` (mark `blocking` when they gate implementation); ACs that cannot be walked get `manual_only`. Do not guess.
- **No AC in the PRD — decision tree**: an empty AC list is legal for E9 (it only checks coverage of ACs that exist), but a walkthrough with no acceptance point is a weak deliverable. In order: (1) derive at least one AC from each requirement's description and confirm it with the user; (2) if the requirement truly cannot be walked (backend-only, permissions, timing), record the AC with `manual_only: true`; (3) only if neither is possible, leave `acceptance` empty and say so in the delivery report. Never invent interactions just to manufacture a walkable AC.
- **Product-spec level only**: what / why / for whom / what counts as done. No table names, class names, API paths, or algorithms in requirements or interaction behaviors.
- **Scenario quality**: steps are real, walkable interaction sequences in business language; every action step has a `prdStepDone` hook; product JS restores the demo baseline on `prd:reset` so scenarios replay cleanly. **View/confirm steps** (open a detail page, look at the empty state, confirm a banner) have no click to hook: product JS must observe the engine and call `prdStepDone` — the golden sample uses a `MutationObserver` on `#prototype`'s `data-active-page` / `data-active-state` / `data-active-version` (attributeFilter), plus one `prd:scenario-start` fallback because re-entering the same state does not change the attribute; value polling is the no-MutationObserver equivalent.
- **Scope discipline**: one page or flow per file — "one page or flow" means **one independently reviewable user-goal loop**: a reviewer can judge it complete without opening another file. Multi-page product = multiple HTML files + an index page, sharing the same design tokens. `pages[]` inside one file are navigation units of that page/flow, never a whole site. The golden sample's apply + approval-list + detail is one loop (submit → approve/reject → inspect), not three files.
- **Template-first**: fill the shell; keep contract IDs/attribute names verbatim; never hand-write engine-rendered containers; brand by replacing the tokens block (variable names unchanged) and mirroring it in spec.json.
- **Language**: artifact language follows the PRD; engine chrome strings auto-select zh/en; IDs and attribute names never change.
- **Rerun stability**: R/AC/Q IDs numbered in PRD order; scenario IDs from S-01 in PRD order. Page/role slugs, IX numbers and anchor names are run-local. On a rerun of the same PRD, compare: R/AC/Q/S ID set stability, 100% section coverage, and record the human-edit volume against the previous run.
- **Version snapshots (accumulate, never rewrite)**: each version builds on the previous one and must not alter it. Viewing an earlier version must never reveal a later version's content. Tag any doc fragment introduced by a version (requirement rules / ACs, scenario table rows, tldr/scope lines, meta rows) with `data-version`; hide text superseded by a later version with `data-version-remove` on the old node plus a new `data-version` node. The version-history section lists only versions ≤ the active one, and the first version (base null) shows no 本版新增/改造 badges.

## Golden example

`examples/leave-approval/` — a publish-neutral team leave-approval flow:

- `PRD.md` — the input PRD (requirements, acceptance criteria, acceptance scenarios, open questions).
- `spec.json` — the fact source derived from it (pages, roles, scenarios with walkable steps).
- `output.html` — the reference output: checker-green, scenario walkthroughs with hints and progress, bidirectional anchors, annotation mode, embedded JSON.

Read `output.html` to see the contract in practice before generating a new page.

## Asset map

```
references/output-contract.md    frozen DOM/JSON/engine/checker contract (authoritative)
references/seakoi-design.md      Seakoi Design visual spec — default brand: color ramps, type ladder, radius, shadows, component looks
references/prd-format.md         reader-first doc-pane format rules
references/agent-reading-guide.md  full reading guide for development-side agents
assets/template.html             the shell to fill (layout + styles + scenario engine + contract JS)
assets/spec.schema.json          spec.json JSON Schema
assets/tokens.css                default design tokens — Seakoi Design values, brand-overridable (template :root mirrors this verbatim)
scripts/check_prd_proto.py       stdlib-only checker (E1–E13, E15; W1–W3)
scripts/sync_assets.py           template ↔ golden block sync (--check / --write)
scripts/fixtures/                checker self-tests (run_fixtures.py, 13 mutants)
examples/leave-approval/         golden example: PRD.md + spec.json + output.html
```
