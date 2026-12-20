# Project memory

## Product intent & audience

- App is an AI chat/assistant platform with evaluation and observability features (originally a single-page app with merged panels).
- Users want clear separation of concerns: minimal scrolling, one topic per page.
- Core areas: Chat, Knowledge Base (file upload, text paste, store stats, reset), Quality (grounding/relevancy gauges, document funnel), Performance (timing, retries, rewrites, heals, pipeline flow, per-step time bars), Healing (corrective-actions timeline / "Clean Pass" state).

## Brand personality & voice

- Clear, focused, utilitarian: each page should show one concern at a glance, not dense dashboards.

## Visual design & UX direction

- Multi-page SPA with a persistent top navbar; active route highlighted.
- Mobile: navbar collapses into a hamburger menu.
- Shared result/question state across routes — asking in Chat instantly populates Quality/Performance/Healing metrics.
- Prefer dedicated full pages over stacked panels; keep Chat page clean and centered with no competing side panels.
- Prefer compact layouts that fit above the fold; avoid merging everything into one long scrollable page.

## Decisions, constraints & rationale

- Architecture: shared context provider holds question results so all pages reflect the latest run without refetching.
- Restructured from one long page into five routes; build compiles and all routes generate.
- User explicitly requested separation by domain (quality, performance breakdown, etc.) to reduce scrolling — treat this as a governing UX constraint.

## Open questions & assumptions

- Page content distribution not visually verified in a browser; some pages may feel too tall or too sparse and need rebalancing.
- Exact naming/grouping of future sections (beyond the five current pages) is open.