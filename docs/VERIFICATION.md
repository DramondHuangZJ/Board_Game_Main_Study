# Local verification — 29 November 2026

The main study is a separate repository, `DramondHuangZJ/Board_Game_Main_Study`, branch `main`. The user requested local testing and will deploy Streamlit later. No hosted deployment or hosted verification is claimed.

- Nine Python tests pass: pure seeded encounters (40 seeds per game), immutable input state, illegal Dragon selection/atomicity, exact consolidation and shrine limits, Azul drafting/overflow/marker/floor scoring and adjacency, persistent revisions/stale-submission rejection/resume/completion, bilingual Streamlit page flow, normalized gameplay export and withdrawal deletion.
- Four Node/jsdom DOM tests pass: real board clicks emit Dragon and Azul action contracts, Chinese read-only review cannot submit a move, and incomplete choices produce instructions rather than an event. These exercise actual component JavaScript in a DOM model, not Chrome rendering.
- Twenty additional complete Azul simulations preserved all 100 tiles through repeated rounds and reached game end. The study encounter itself can finish earlier, as disclosed.
- The actual server at `http://127.0.0.1:8503` was tested via Streamlit's WebSocket/custom-component protocol. English and Chinese sessions played both games through their real encounter targets, used the component callback API to update persisted revisions, fetched both texture resources and checked exact bytes, navigated Previous/Return, completed both quiz/handoff paths and the debrief, then resumed completed state. Final cold-start results using the main project's own virtual environment are in `local-verification.json` (six participant turns in each game/language; Azul also completed a wall-tiling round).
- Native browser/in-app browser control timed out. No fresh visual browser inspection, screenshots, mobile-browser check, external questionnaire-provider test or durable cloud-storage test is claimed. CSS is responsive, keyboard buttons have labels, and a native text-control fallback is included; these do not amount to a full accessibility audit.

Code and data are separate: `.venv`, node_modules, caches, local database, exports and secrets are ignored. Published verification contains no resume tokens, cookies or participant identifiers. Preview records are excluded from default analysis exports. The main app's collection gate includes gameplay approval; all real research approvals are still unset.

The original pilot folder and its Git branch are unchanged. Versioned lessons and approved-reference material were copied into the new application; sources/ and original research documents were not edited.

Repeat checks using the commands in README.md. The local server is intentionally left running for review. The remaining decisions are listed in RESEARCH_DECISIONS.md.
