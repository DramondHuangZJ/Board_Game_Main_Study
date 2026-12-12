# DeepSeek teaching helper · 12 December 2026

Implemented in the main-study repository only. The pilot is unchanged. This is a bilingual text-chat coach with a robot avatar, not an autonomous player. It is available to assigned AI participants during the current learning/play stage. Control participants, scored quizzes, handoffs and completed sessions cannot call it. The deterministic computer opponent is unchanged.

## Configure your key

Keep the key out of chat, source code, screenshots and GitHub. Create or edit `.streamlit/secrets.toml` in this project, preserving any existing settings:

```toml
AI_HELPER_ENABLED = true
DEEPSEEK_API_KEY = "REPLACE_WITH_YOUR_PRIVATE_KEY"
DEEPSEEK_MODEL = "deepseek-flash"
```

The real secrets file is ignored by Git. `.streamlit/secrets.example.toml` is a template only; editing that template does not configure the app. Environment variables override secrets. `.env` is not automatically loaded. Restart the local Streamlit process after changing secrets.

```sh
.venv/bin/python research/check_deepseek.py
.venv/bin/python research/check_deepseek.py --live
.venv/bin/python -m streamlit run app.py --server.port 8503
```

The first command only checks configuration and the local knowledge base; it makes no API calls or charges. `--live` sends one canned English rule question and checks response/source format, without participant data. It incurs provider usage. Open http://127.0.0.1:8503 from a fresh start link, choose English or 简体中文, select the preview AI group, start and continue from the product page to the rules page. Expand “AI game coach” / “AI游戏教练”. Repeat with the preview control group to confirm chat is absent. Existing sessions preserve their saved assignment; old sessions without one are migrated to control with `legacy_no_ai` metadata.

For deployment later, add the same settings in Streamlit Community Cloud → app settings → Secrets. The key belongs on the Streamlit server, never in browser JavaScript. The current official API example uses `deepseek-flash`; this implementation calls the fixed HTTPS chat endpoint with Bearer authentication, thinking disabled and JSON responses. Model availability/aliases may change; verify the account and freeze the study configuration before recruitment. Official references: [DeepSeek API introduction](https://api-docs.deepseek.com/) and [Chat Completions](https://api-docs.deepseek.com/api/create-chat-completion/).

## How the knowledge base works

No fine-tuning or vector database is needed for this small corpus. Each request combines:

1. Study-specific encounter limits, which override the full-game lesson where they differ.
2. Bilingual rule and closing sections from `config/games.json`, with stable source IDs and rule-page references. Comprehension questions and answer keys are not sent.
3. Two relevant strategy notes from `knowledge/strategy.json` and two relevant worked explanations, selected using English words/Chinese character pairs. All core rule sections are included, so retrieval cannot omit a central rule. Strategy notes are explicitly optional heuristics.
4. During play, a structured summary of visible board contents, scores and selected legal-option lists, plus up to four prior exchanges for the same game, replayed in the response JSON format with their cited documents retained. Portuguese-game summaries explicitly state pattern-row capacities, counts, completion and wall-tiling readiness. During rules learning no board is claimed.

There is no live web search, rulebook upload, screenshot interpretation, tool execution or automatic move. The summary omits the seed, hidden bag/discard data, covered castle symbols, website identifiers and resume capability. Free-text questions/history are sent verbatim and can still contain information entered by the participant; the interface asks them not to enter personal information. Responses are displayed as plain text. Source IDs must belong to the supplied knowledge. A valid source ID is not proof that every sentence is correct; actual answer quality still needs evaluation.

For better teaching, edit the shared rule text when correcting a rule; edit the strategy file when adding a heuristic. Give each tip a stable ID, English/Chinese title and body, a reason, a short example and its limits. Have a knowledgeable reviewer check the distinction between taking an exact pair and consolidating a same-type group, shrine timing/height, all-of-one-color drafting, single-line placement, overflow, wall-scoring timing and adjacency. Do not put quiz answers or participant data in knowledge files. For a larger future corpus, extract reviewed rulebook text into small source-labelled chunks and add semantic retrieval; do not blindly upload an entire rulebook and assume the model has learned it.

The teaching prompt asks for answer → reason → short example/next step → at most one learning question. It favors hints over supplying a complete best move. A future stronger move-recommendation feature should enumerate and validate candidate moves with the game engine, then ask the model to explain those candidates. The current coach does not guarantee legal coordinates or optimal strategy.

## Evaluate before recruitment

`knowledge/evaluation_cases.json` contains 16 English/Chinese cases with reviewer expectations. Offline checks confirm the expected source material is present. To obtain actual model outputs for all cases:

```sh
.venv/bin/python research/check_deepseek.py --evaluate
```

This makes 16 paid requests and saves `exports/tutor-evaluation.json` locally, excluded from Git. Review each answer for rule accuracy, study-scope fidelity, source relevance, language quality, beginner clarity and appropriate uncertainty. Check refusal of quiz-answer requests and hidden-tile predictions. Add real confusing questions, adversarial instructions and representative board states; these 16 text-only cases are a starting set, not validation of all gameplay advice. Compare candidate models on the same cases before selecting one. Record model, prompt and knowledge versions; do not change them silently mid-cohort. A model alias can change at the provider even if the configured string stays the same.

## Assignment, data and limits

AI access is balanced within each counterbalanced game-order group, saved once in a transaction and preserved on resume. Preview can force an arm for test records only; collection cannot. AI access is optional; assignment and actual usage differ. External questionnaire links include server-saved `ai_group` (0/1). The merge tool uses the website assignment as authoritative and rejects a conflicting imported group. This does not define the final statistical analysis or a manipulation check.

`tutor_requests` records question/answer, success/failure, sources, prompt version, knowledge SHA-256, requested/served model, token counts, latency, board revision and timestamps. It never records the API key or raw provider errors. Exports are private research data; chat free text may contain personal information. Default exports exclude test and unfinished sessions. Withdrawal deletes local chat and assignment rows along with other website records. It cannot retract content already processed by DeepSeek; provider retention/deletion terms need separate review.

There is one pending request per participant, a three-second cooldown and 20 request attempts per participant/game, including failures. Replies are capped at 700 generated tokens and four history exchanges. These controls limit individual use; they are not a global spending cap. Configure account-level limits/alerts where available and monitor usage before recruitment. Failed authentication, balance, timeout, malformed output or invalid source IDs produce a friendly message without stopping gameplay. No automatic retries duplicate billable requests. Late answers are rejected if the page or board changed. Historical chat labels its board revision.

Collection stays blocked pending the existing study approvals plus `ai_protocol_approved`, `ai_transfer_approved` and `ai_kb_approved` in `config/study.json`, the enabled helper and a configured key. Consent, external-provider processing/retention, approved translations, intervention instructions, outage handling, persistence and the treatment analysis must be finalized before collecting real participant data. Approval flags are declarations by the researcher, not an independent ethics check.

## Verification boundary

Mock API tests exercise bilingual chat, access controls, sanitized failures, source validation, concurrent requests, assignment/resume and local deletion. They cannot establish actual DeepSeek connectivity, response accuracy, latency, cost or policy compliance. The researcher configured the key and live local/cloud rule replies have been tested. The app is deployed at https://boardgamemainstudy-n3tz4qcnuzpyj5bm5zxcwh.streamlit.app/ . Full bilingual teaching-quality evaluation remains required; see VERIFICATION.md for the latest scope and results.
