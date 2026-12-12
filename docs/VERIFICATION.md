# Hosted click verification and coach follow-ups · 12 December 2026

The updated board was verified on the public Streamlit URL in the affected preview session. The previously unresponsive Factory 2 blue tile registered a selection, clicking the complete first pattern-row area showed its selected state, and Confirm advanced the persisted human turn from 0 to 1 with a computer response and no browser errors. Reloading preserved turn 1. No cloud reboot was needed for this code deployment.

The updated cloud secret produced a real Chinese rule reply with sources and board revision 0. A later follow-up exposed a separate format issue: replaying earlier assistant answers as plain text led to non-JSON model responses, which strict validation correctly rejected. This was reproduced in a controlled live API call. Follow-up history now uses the same JSON contract as new replies; previously cited sources stay in context. Public-board summaries also include explicit row capacities/counts/completion and wall-tiling readiness to reduce ambiguity. The prompt version is teaching-2. Failure messages distinguish connection, format, source, and service problems; server diagnostics record only internal error codes, with no key or chat text.

39 Python tests and eight component DOM tests pass. The repaired hosted follow-up succeeded: after the confirmed move, the coach identified one blue tile in a full first pattern line and correctly explained that wall tiling must wait until the shared supply is empty. The displayed reply cited PT-W4 and PT-R3 and was saved against board revision 1. A final prompt refinement (teaching-3) asks for plain language instead of internal board-field names. The subsequent hosted follow-up also succeeded under teaching-3: the coach explained that drafting can continue, the full first line cannot accept more tiles, and another legal row or the floor must be used. It returned plain Chinese without raw field names, cited supplied sources and remained associated with revision 1. The cloud tab was left open for researcher review. These checks do not replace a full bilingual teaching-quality review.

# Board click fix and cloud AI recovery · 12 December 2026

The researcher updated the cloud secret. A real question submitted on the deployed Portuguese-game play page returned a Chinese explanation with PT-R2, PT-W1 and PT-T1 references and board revision 0. This confirms hosted DeepSeek authentication and one grounded reply; it is not the full teaching-quality evaluation.

The reported unresponsive board was reproduced in Chrome: click targets were repeatedly detached during interaction. The custom component measured the iframe document's scroll height plus padding, which can grow with the iframe viewport; every parent render also rebuilt all controls. The fix measures only the content root, sends height changes only when needed and ignores identical parent render messages. A server render ID lets rejected moves recover even if the game revision stays unchanged. A new widget key refreshes existing board instances. Pattern rows accept clicks across their full area and keyboard Enter/Space; selected source/color/count/destination and next steps are shown explicitly, with Clear selection.

37 Python tests and eight component DOM tests pass. New tests cover parent-height feedback, stable nodes under repeated renders, full-row/keyboard feedback, readonly rows and retry after a rejected move. A real local Chrome session selected a factory color, selected the full fifth pattern row and confirmed a persisted move: human turns advanced from 0 to 1, the computer responded and no browser error was logged. Hosted verification of the updated board follows the code push.

# Hosted Streamlit check · 12 December 2026

Deployed main-study URL: https://boardgamemainstudy-n3tz4qcnuzpyj5bm5zxcwh.streamlit.app/ . The Streamlit workspace lists Board_Game_Main_Study, branch main, entrypoint app.py. The app initially showed its inactivity sleep screen and was successfully woken in Chrome.

A fresh Chinese AI preview loaded the rules and enabled the question form. Submitting a canned rule question returned the application's authentication warning, corresponding to HTTP 401 from DeepSeek. The configured cloud credential is not being accepted; successful hosted AI responses are not claimed. No secret editor or API key value was inspected. The earlier local live checks below succeeded with the local configuration.

An English control preview loaded product and rule pages without the AI coach. Its Portuguese-game play page loaded the interactive factories, pattern/floor controls and Confirm button, without the AI coach or an application exception. No gameplay moves or external questionnaires were submitted in this hosted check. Both sessions are preview/test records. Correcting the cloud credential and repeating the hosted AI request remain necessary. A main-app reboot was then confirmed through Streamlit workspace controls. A fresh AI preview after that reboot returned the same authentication warning, so a restart did not resolve it. The earlier test resume link was invalid after the reboot; cloud persistence and restore behavior remain an observed unresolved issue, not merely an assumed storage limitation.

# Live DeepSeek connection · 12 December 2026

After the researcher configured the private local TOML file, the real `deepseek-flash` API returned an English explanation distinguishing exact matching from same-type consolidation. The response passed source-ID/format checks and was manually checked against the supplied rules.

A fresh Chinese AI preview was then exercised in Chrome. Submitting a question through the website about taking only one of three blue tiles returned a real Chinese response explaining mandatory all-of-one-color collection, single-pattern-line placement and overflow. The interface displayed references PT-R2, PT-W1, PT-R3 and PT-T1. The key was not printed, exported or committed. The local app remains at http://127.0.0.1:8503.

These are two successful smoke checks, not completion of the 16-case live evaluation, validation of arbitrary board advice, or a hosted deployment. Earlier missing-key results below describe the initial implementation check before configuration.

# DeepSeek coach · 12 December 2026

Main-study app version `main-0.3.0-ai-tutor`, protocol `main-ai-access-1`. The pilot repository is unchanged. The main app runs locally at http://127.0.0.1:8503; no hosted deployment is claimed.

- 37 Python tests pass, including bilingual mock chat for both games, balanced/stable AI assignment, control/quiz/review gates, hidden-state filtering, malformed responses and outages, concurrent reservations, quota/cooldown, source validation, changed-board rejection, withdrawal during a request, and authoritative survey-group merging. Existing gameplay and export tests pass.
- Four JavaScript board-control tests pass.
- Actual local Streamlit WebSocket sessions played both games through six participant turns in each language (including Portuguese wall tiling), checked component textures, Previous/Return, completion and resume. Results: `local-verification.json`.
- Actual AI/control sessions in both languages verified learn/play availability and quiz/Previous denial, without provider requests: `tutor-local-verification.json`.
- Chrome showed the Chinese rules page with the expanded AI panel, provider-processing notice and missing-key message, with no application exception. This was a desktop visual check, not a mobile/accessibility audit.
- The private key is unconfigured. No real DeepSeek call, model teaching-quality validation, paid usage or external-provider storage test is claimed. Mock responses exercise the integration but do not verify model correctness. Sixteen bilingual knowledge/evaluation cases pass offline source-coverage checks. See AI_HELPER_SETUP.md for the live check and human evaluation.

# Neutral labels, images and caption removal · 9 December 2026

Visible labels are Chinese game / 中国游戏 and Portuguese game / 葡萄牙游戏. Six built-in imagegen edits removed commercial wordmarks, publisher logos/credits and branded board titles. New images were inspected visually and OCR-checked; instructional labels and numeric game details remain. All image captions are removed at the shared renderer, branded official figure panels and external rulebook buttons are no longer shown, and original branded illustrations/screenshots are retired to an ignored local archive. Source attribution and stable internal IDs remain in research records; Git history is not rewritten.

11 Python tests pass, including fresh English and Chinese end-to-end assertions rejecting the original game names in visible titles, headings, text and captions. Both languages passed real local Streamlit sessions with interactive moves, component texture delivery, Previous/Return, completion and resume. Four JavaScript board-control tests also pass. Main-study hosted deployment is not claimed.

Current names/images are versioned separately from older participant sessions. Earlier sessions open the material-version notice and must start a fresh preview. No data migration or response-key change was made. Browser visual control was not used for this release; validation combines direct edited-image inspection, OCR, automated UI tests and running-server protocol checks. This presentation update does not establish rights clearance for the underlying art/materials.

---

# Local verification — 29 November 2026

The main study is a separate repository, `DramondHuangZJ/Board_Game_Main_Study`, branch `main`. The user requested local testing and will deploy Streamlit later. No hosted deployment or hosted verification is claimed.

- Nine Python tests pass: pure seeded encounters (40 seeds per game), immutable input state, illegal Dragon selection/atomicity, exact consolidation and shrine limits, Portuguese game drafting/overflow/marker/floor scoring and adjacency, persistent revisions/stale-submission rejection/resume/completion, bilingual Streamlit page flow, normalized gameplay export and withdrawal deletion.
- Four Node/jsdom DOM tests pass: real board clicks emit Dragon and Portuguese game action contracts, Chinese read-only review cannot submit a move, and incomplete choices produce instructions rather than an event. These exercise actual component JavaScript in a DOM model, not Chrome rendering.
- Twenty additional complete Portuguese game simulations preserved all 100 tiles through repeated rounds and reached game end. The study encounter itself can finish earlier, as disclosed.
- The actual server at `http://127.0.0.1:8503` was tested via Streamlit's WebSocket/custom-component protocol. English and Chinese sessions played both games through their real encounter targets, used the component callback API to update persisted revisions, fetched both texture resources and checked exact bytes, navigated Previous/Return, completed both quiz/handoff paths and the debrief, then resumed completed state. Final cold-start results using the main project's own virtual environment are in `local-verification.json` (six participant turns in each game/language; Portuguese game also completed a wall-tiling round).
- Native browser/in-app browser control timed out. No fresh visual browser inspection, screenshots, mobile-browser check, external questionnaire-provider test or durable cloud-storage test is claimed. CSS is responsive, keyboard buttons have labels, and a native text-control fallback is included; these do not amount to a full accessibility audit.

Code and data are separate: `.venv`, node_modules, caches, local database, exports and secrets are ignored. Published verification contains no resume tokens, cookies or participant identifiers. Preview records are excluded from default analysis exports. The main app's collection gate includes gameplay approval; all real research approvals are still unset.

The original pilot folder and its Git branch are unchanged. Versioned lessons and approved-reference material were copied into the new application; sources/ and original research documents were not edited.

Repeat checks using the commands in README.md. The local server is intentionally left running for review. The remaining decisions are listed in RESEARCH_DECISIONS.md.
