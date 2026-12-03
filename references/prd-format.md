# Doc-pane format rules (reader-first)

The right pane reads like a good cloud document: a reader grasps the page in 30 seconds, then drills into any requirement in one click. These rules are format-level and product-neutral; the frozen structure lives in `output-contract.md` §3.

The scenario guide (`#scenario-guide`) and page note (`#page-note`) above the doc body are **engine-rendered from spec.json** — never hand-write them. The rules below govern the doc body you fill.

## Section order

1. `meta` — title, version, source, scope (one line each; a small key-value table works well).
2. `version-history` — **engine-rendered from `versions[]`; never hand-write.** Lists each version (label · date · base · summary) with its per-feature changes (type badge + points + requirement links), highlights the active version, and marks requirements changed in the active version. Render only when `versions[]` is present.
3. `tldr` — **0 速读 / TL;DR**: ≤5 bullets, one screen. What this page does, for whom, the core flow, what is explicitly out, what is still undecided.
4. `background` — why this exists; the problem in 2–4 sentences. No history essays.
5. `scope` — in / out as two short lists or one two-column table.
6. `requirements` — overview table (ID · title · priority · status · states), then one card per requirement. Cards changed by the active version carry a red "本版新增/改造" badge and a red left border.
7. `boundaries` — the three "is-nots" (not production code / not final visual design / not acceptance evidence) plus the illustrative-data statement.
8. `open-questions` — every Q-xxx; `blocking: true` visually emphasized (red/bold). If none, the section still exists and says "无 / None".
9. `agent-guide` — pre-filled by the template; never rewrite or duplicate it.

Sections 4–5 may be merged or omitted when the PRD is tiny; `meta`, `version-history` (when versions exist), `tldr`, `requirements`, `open-questions`, `agent-guide` are mandatory.

## Requirement cards

One `<section class="req-card" data-doc-id="R-xxx">` per requirement:

- **Header**: `R-xxx · title` + priority badge (P0/P1/P2) + status (confirmed/draft/open).
- **Description**: 1–3 sentences, product language (what/why/for whom).
- **Rules**: ≤5 bullets. More than 5 → convert to a table (rule · detail). Never a 12-item bullet wall.
- **Acceptance**: each AC-xxx with its full testable text ("when X, then Y, observable as Z"). Acceptance lives here as text, not only as IDs in the JSON. ACs with `manual_only: true` get a visible 「人工验证 / manual verification」 tag — they are binding but not walkable in the prototype.
- **States**: chips listing the switchable states this requirement participates in.
- **Link back**: the "在原型中查看 / View in prototype" button (`data-target="R-xxx"`, chrome).

## Writing rules

- Short paragraphs (≤3 sentences). Long enumerations become tables. Every list ≤5 items unless it is a table.
- Every requirement must be pointable back to the prototype (anchor contract) — a requirement with no UI anchor is a checker error, not a style choice.
- Acceptance criteria are observable statements, not intentions ("体验良好" is not acceptance).
- Do not restate the prototype pixel-by-pixel in prose; the prototype shows, the doc explains rules and boundaries.
- No implementation vocabulary: no table names, class names, API paths, algorithms. Interaction behaviors say what happens after a click, not which endpoint is called.
- Undecided things are questions, not silent assumptions: write them into `open-questions` with a blocking flag, and ask the user.

## Reading feel

- Sticky outline (`#doc-outline`) mirrors the doc-body sections; long secondary content collapses into `<details>` (requirement cards themselves stay open).
- Tables for comparisons and long lists; badges for priority/status; muted text for meta.
- Artifact language follows the PRD. Engine chrome (rail headings, guide prompts, change badges, state labels, 标注模式/场景/原型/文档…) auto-selects zh/en from `<html lang>`; the labels you write (doc sections, cards, buttons like 在原型中查看) follow the artifact language. IDs and attribute names never change.
