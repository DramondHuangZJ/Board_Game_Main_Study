# Board Game Main Study — interactive development preview

A **separate application and repository** for interactive Chinese game and Portuguese game encounters, in English and Simplified Chinese. The pilot application is unchanged. It includes an optional DeepSeek coach with saved AI/no-AI assignments. It remains a development preview, not approved for recruitment. See [AI helper setup](docs/AI_HELPER_SETUP.md).

## Run locally

Python 3.11 or 3.12:

```sh
cd '/Users/dramond/.codex/.chatgpt-projects/g-p-6a8abbc6e30c8191aa8cd7203958ed24/main_study_streamlit'
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m streamlit run app.py --server.port 8503
```

The environment is already prepared on this computer. Open http://127.0.0.1:8503 . The terminal process must remain running.

## What participants do

Counterbalanced game order → illustrated product/rules → interactive encounter → five comprehension questions → external questionnaire → second game → debrief. Quick review is enabled only in preview and can skip encounter/question completion; turn it off with `PILOT_QUICK_REVIEW=false` for a compulsory walkthrough. Saved pages can be reviewed with Previous/Return controls. Only confirmed game moves are durable; unconfirmed board selections are not saved.

Click tiles and destinations on the interactive board, then confirm the move. Text controls in the accessibility expander operate the same server-side engine. The computer opponent uses deterministic rules. Separately, assigned AI participants can use a bilingual, read-only DeepSeek coach on the rules and play pages when configured. Its moves are automatic; scores and public board states update after each move.

### Short encounter scope

These are **shortened study encounters, not complete retail implementations**. Default exposure: six participant turns per game; Portuguese game additionally requires at least one completed drafting/wall-scoring round. Participants may continue after the target. Chinese game uses a disclosed 8×8 / 6×6 / 4×4 custom practice castle (116 tiles), full 8×8 personal realms, exact-pair collection, alternative actions, legal placement, mandatory consolidation, shrine limits and height scores. The countdown/final-round system is taught in the lesson but is not played in this short encounter. If the castle empties, the encounter ends. Shrine values shown in review are provisional end-game values, not awarded immediately.

Portuguese game uses five four-tile factories, the shared center and first-player marker, one-color drafting, pattern lines, overflow, wall scoring, floor penalties, round refills and game-end bonuses if a full wall row is reached. The first player begins round one; later starter order follows the marker. A short encounter can finish before a retail game's end; current scores are not a full-game win/loss outcome.

AI-generated component **materials** are reused under exact code-rendered symbols/colors and accessible labels. Letter/number codes on Chinese-game tiles preserve type/symbol identity; this is a digital learning representation, not an exact commercial artwork reproduction.

## Architecture and data

`app.py`: bilingual flow, component host, accessible controls and protected researcher dashboard. `game_component/index.html`: buildless, responsive, keyboard-operable HTML/JS board with Streamlit's component bridge. `pilot/gameplay.py`: pure deterministic rules. `pilot/storage.py`: private SQLite transactions, stable randomized order, opaque resume capability, move revisions and stale/double-submit prevention. `play_states` contains current JSON board states; `play_events` contains accepted actions, revisions, state hashes and timestamps. Existing quiz, handoff and page timing tables remain. Empty legacy trial tables are retained for export compatibility, not presented as gameplay results. `pilot/runtime.py` refreshes changed Python modules together during hot updates.

The local database is `data/pilot.sqlite3`, excluded from Git. Preview records are test-only and excluded from default exports. Resume tokens/cookies are never exported. Withdrawal deletes gameplay states/events, tutor chat and AI assignments as well as other saved answers. AI assignments and usage/source/version metadata are included in protected research exports. Researcher exports: `.venv/bin/python admin.py --include-tests export --output exports/review.zip`. Set `PILOT_ADMIN_PASSWORD` for the protected `?researcher=1` dashboard. No real credentials are included.

## Validation

```sh
.venv/bin/python -m pytest -q
npm ci --cache .npm-cache --ignore-scripts
npm test
.venv/bin/python research/verify_local.py
# With AI_HELPER_ENABLED=true (no paid requests):
.venv/bin/python research/verify_tutor_local.py
```

The server checks require a local server and create test-only sessions. verify_local.py plays both games through their targets in both languages, checks texture delivery, Previous/Return, completion and resume. verify_tutor_local.py checks AI/control access without calling DeepSeek. Desktop Chrome checks confirmed real cloud AI rule replies and a confirmed board move. Follow-up handling and broader teaching quality are documented in docs/VERIFICATION.md.

## Streamlit deployment

GitHub: https://github.com/DramondHuangZJ/Board_Game_Main_Study (public). Branch `main`; file `app.py`; Python 3.12. Full entrypoint URL: https://github.com/DramondHuangZJ/Board_Game_Main_Study/blob/main/app.py . Deploy from this public repository; keep the API key in Streamlit Secrets. Use `PILOT_MODE="preview"`; set `PILOT_PUBLIC_URL` to the eventual deployment URL. The main app is now deployed at https://boardgamemainstudy-n3tz4qcnuzpyj5bm5zxcwh.streamlit.app/ . Hosted English/Chinese pages and the control-group board were checked. After the researcher corrected the cloud secret, a real Chinese coaching reply with rule references was verified on the hosted play page. Earlier local live API/chat checks passed. See docs/VERIFICATION.md.

Community Cloud's local disk is not approved durable storage for real study data. Before recruitment, approve the protocol/stimuli, exact exposure/starting layout, computer policy, real survey URLs/returns, Chinese translation, ethics/contact/retention details, and persistent storage. See `docs/RESEARCH_DECISIONS.md`. Collection mode is intentionally blocked until these checks, including gameplay and AI protocol/transfer/knowledge approvals, are configured.

Participant presentation uses neutral labels and logo-free AI illustrations. Small image captions and branded source-figure panels are removed. See docs/NEUTRAL_PRESENTATION.md for retained internal IDs and source provenance.

## REV-002 survey and export compatibility

The public game_id is exactly `Chinese game` or `Portuguese game` in both languages. The order field uses the same English labels. Use these values in the survey export alongside participant_id. Earlier private database keys are accepted on import and normalised before duplicate checks. Existing SQLite data stay in place. The paired diagnostic mean_portuguese_minus_chinese compares two game packages. It does not estimate a causal effect of culture.

## AI helper

Add `AI_HELPER_ENABLED=true`, your private `DEEPSEEK_API_KEY` and `DEEPSEEK_MODEL="deepseek-flash"` to `.streamlit/secrets.toml`. Restart Streamlit and start a fresh AI preview session. Do not commit or paste the key into chat. Run `.venv/bin/python research/check_deepseek.py` for an offline configuration check, then add `--live` for one paid provider test. Full instructions, knowledge editing and bilingual evaluation: [docs/AI_HELPER_SETUP.md](docs/AI_HELPER_SETUP.md).
