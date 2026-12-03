# Reading guide for coding agents

You are a development-side coding agent and you received an `illustrated-prd` HTML page (possibly with a `spec.json` sidecar). This guide tells you how to extract requirements from it correctly. The page itself embeds a bilingual summary of this guide in the doc section `[data-doc-id="agent-guide"]`.

## 1. Extract the fact source

- Parse the text content of `<script type="application/json" id="prd-spec">` as JSON. That object is the **complete, authoritative requirement spec** for this page.
- If a `spec.json` sidecar was delivered, it is deep-equal to the embedded JSON; either is fine.
- Do not scrape requirements from rendered prose when the JSON is available — the prose is for humans.

## 2. ID conventions

| Prefix | Meaning | Where in JSON | DOM anchor |
|---|---|---|---|
| R-xxx | requirement | `requirements[]` | `data-spec-id` (prototype) ↔ `data-doc-id` (doc card) |
| AC-xxx | acceptance criterion | `acceptance_criteria[]` | rendered inside the R card |
| IX-xxx | interaction | `interactions[]` | `data-interaction` on the prototype element |
| Q-xxx | open question | `open_questions[]` | open-questions section |
| S-xx | acceptance scenario | `scenarios[]` | left rail button `data-scenario` (engine-rendered) |

Page blocks carry `data-page="<page-id>"` (ids are slugs from `pages[]`, not prefixed). R / AC / Q / S IDs are stable across reruns of the same PRD (numbered in PRD order); reference them in your implementation plan, commits, and tests. AC `text` and Q `question`/`blocking` are verbatim-stable, as are requirement `title` and scenario `title`/`star`/`start`/`role`; requirement `description`/`rules` follow the PRD but may be meaning-preserving paraphrases, and scenario `short`/`goal` are authored narratives (not verbatim-stable). IX numbering, page/role slugs and `ui_anchors`/`step.sel` naming are run-local: they only need to be consistent within one generated page, not across reruns.

## 3. What is contract and what is not

- **Contract**: `requirements` (description, rules), `acceptance_criteria`, `interactions.behavior` (product-language cause→effect), priority/status, the scope in `meta.scope`, and `scenarios` (each scenario is an executable acceptance walkthrough; its `ac_refs` tie steps to ACs).
- **Structure, not contract**: `pages` (navigation units; `change` new/mod/old and `entry` describe renovation scope in delta PRDs; `old` = explicitly out of scope), `roles` (demo identities), `tokens` (design tokens — reuse only if the team's design system has not superseded them).
- **NOT contract**: `data_policy` is `"illustrative"` — every name, date, number, and record shown in the prototype is **fake demo data**. Do not infer field names, table schemas, enums, or API shapes from it. The visual design (colors, spacing, exact layout) is clarification-grade reference, not a signed-off design spec.

## 4. Open questions gate implementation

For each `open_questions[]` entry with `blocking: true`: the related detail is **not decided**. Do not implement your own guess; surface the question to your user/PM first. Non-blocking questions may be implemented with a stated assumption, recorded as such.

`acceptance_criteria[].manual_only: true` marks ACs that cannot be walked in the prototype (e.g. backend-only behavior). They are still binding acceptance criteria — verify them manually in your test plan; no scenario covers them by design.

## 5. Dual channels, one source

- **Text channel**: the embedded JSON + DOM anchor contract (this guide).
- **Vision channel**: screenshot the page — left rail lists acceptance scenarios and pages, center is a high-fidelity interactive prototype, right is the PRD pane with a step-by-step scenario guide. Clicking a rail scenario walks the flow: the next element gets a green hint outline and the guide tracks progress. Annotation mode overlays requirement IDs. Useful for layout, hierarchy, state and flow comprehension.
- Both channels derive from the same spec.json. If they ever appear to disagree, the JSON wins and the discrepancy is a defect to report.

## 6. Boundaries of the artifact

The page is a clarification artifact: **not production code** (its inline JS is illustrative demo logic), **not a final visual design** (design sign-off goes through the team's design toolchain), **not acceptance evidence** (acceptance is judged against AC-xxx texts). The scenario engine and its hooks (`prd:reset`, `prd:scenario-start`, `prd:helper`, `prdStepDone`) are **demo scaffolding**, not an architecture recommendation — design your own implementation against the requirements and ACs.

## 7. Suggested consumption order

1. `meta.scope` + `meta.prd_mode` — confirm which page/flow you are building; delta mode means renovating an existing product (read `pages[].change`/`entry` for what is kept vs changed).
2. `open_questions` — check blocking items before planning.
3. `requirements` by priority (P0 first) — plan tasks per R-xxx.
4. `acceptance_criteria` — turn each AC into a test case; note `manual_only` ones.
5. `scenarios` — walk each starred scenario in the page (or read its steps) to understand the intended end-to-end flows; `ac_refs` tell you which ACs each walk exercises.
6. `interactions` — map IX-xxx to UI events; behaviors are product-language, design the API yourself.
7. Prototype states (`requirements[].states` + state switcher) and roles — enumerate edge-state and permission UI work (empty/error/permission…).
