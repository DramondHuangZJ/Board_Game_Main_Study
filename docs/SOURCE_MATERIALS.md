Material provenance copied from the pilot release. This is a source record, not the main-study gameplay protocol; see README and RESEARCH_DECISIONS for the latter.

# Game material sources and visual provenance

Sources were accessed 24–25 November 2026. No full copyrighted rulebook or original publisher photograph is included in the public repository. The researcher requested real-product imagery and selected rulebook captures; this release uses labelled AI product renderings, high-quality AI component illustrations and small official diagram captures in a separate optional reference section.

| Game/material | Primary source | Use |
| --- | --- | --- |
| Chinese game product facts and appearance | [publisher record retained in historical source inventory] | Theme, components, 45-minute playtime; publisher's current 1–4-player listing includes a solo mode. The pilot uses the multiplayer beginner setup (2–4), not its solo opponent. |
| Chinese game product reference | https://horribleguild.com/us/wp-content/uploads/2021/07/DC_WEB_Content-1024x562.jpg | Visual reference for generated rendering; not redistributed as a standalone asset. |
| Chinese game tabletop reference | https://horribleguild.com/us/wp-content/uploads/2021/07/DC_WEB_Img06.jpg | Visual reference for actual ivory rectangular tiles and symbols. |
| Chinese game official English rules | https://www.dropbox.com/scl/fi/obj1v4l91tdpu998cmwky/DC_Rulebook-EN_v02_Web.pdf?rlkey=9mz7tkbxgl9vyx4f9spbgmqnu&dl=0 | 20-page publisher-linked edition; printed/PDF pp.2–3 setup/components, p.5 actions, p.6 placement/consolidation, p.7 shrines, p.9 countdown/final round. Beginner setup without Spirit/Dragon cards is explicitly supported on p.3. |
| Portuguese game original product facts and appearance | [publisher record retained in historical source inventory] | Original Portuguese game, 2–4 players, 30–45 minutes; components. Do not substitute a sequel or expansion. |
| Portuguese game product reference | [publisher record retained in historical source inventory] | Visual reference for generated rendering; not redistributed as a standalone asset. |
| Portuguese game setting | [publisher record retained in historical source inventory] | Portuguese decorative tile/Royal Palace of Évora setting. |
| Portuguese game official English rules | [publisher record retained in historical source inventory] | Two wide PDF spreads containing several printed pages: printed pp.2–4 on PDF page 1; printed pp.5–6 on PDF page 2. Original colored-wall rules, not gray-wall variant or special boards. |

## Assets used by participants

| Asset | Type and status |
| --- | --- |
| `chinese_product_v1.png` | Built-in ImageGen rendering based on two official photographs. Real-product appearance reference; generated details need researcher review. |
| `portuguese_product_v1.png` | Built-in ImageGen rendering based on official product photograph. Same neutral surface, 3:2 frame, camera treatment and intended visual salience. Generated markings need review. |
| `dragon_rule_tiles.png` | Selected official rulebook p.6 tile-type figure. |
| `dragon_rule_groups.png` | Selected official rulebook p.6 group-adjacency figure. |
| `portuguese_rule_board.png` | Selected official rulebook printed p.2 board detail (PDF spread 1). |
| `portuguese_rule_tiling.png` | Selected official rulebook printed p.4 wall-tiling figure (PDF spread 1). |
| `chinese_trial_v1.png`, `portuguese_trial_v1.png` | High-quality AI-rendered real-product tile selection scenarios. |
| `chinese_scoring_v1.png`, `portuguese_scoring_v1.png` | High-quality AI-rendered component close-ups for worked examples. |
| `*_example1.svg`, `*_example2.svg` | Archived initial schematic assets, no longer referenced by participant pages. |
| `*_hero.svg` | Earlier abstract assets retained for history; no longer referenced by product pages. |

AI renderings are not evidence of rules, precise component counts or commercial product quality. No publisher endorsement is claimed. Permission/licence status for public participant use of the official figure excerpts remains part of the recruitment review. The user specifically requested these captures; that request does not establish a publisher licence.

The figure extraction script `research/capture_rule_figures.py` renders selected rectangles from locally acquired PDFs and excludes rulebook prose. Inspect every capture after regenerating. `research/build_materials.py` generates configuration and original schematic diagrams. Do not regenerate or change stimuli during active recruitment without a documented version change.

## Matched presentation audit

Both games retain three trial decisions and five comprehension questions. On 29 November 2026, Portuguese game was expanded into five illustrated instructional cards: factory selection, center selection, pattern-line placement/overflow, wall transfer and scoring, followed by round/game-end rules. Four new AI-rendered before/after teaching images augment its existing scoring image. Chinese game was subsequently expanded to a full play-area orientation and six illustrated cards (see the update below); the lessons no longer claim matched length or image exposure. Reassess presentation balance, reading effort and instruction exposure before recruitment. The AI pictures use simplified board fragments and approximate decoration; captions state exact moves/counts, and flat printed wall spaces are distinguished from raised placed tiles. Official rules were rechecked on 29 November. Product facts such as full-game duration are not altered to make the games identical.

The CNY 299 displayed scenario is a matched experimental placeholder, not a verified current price. Source URLs, rule sections and keys are stored in the versioned configuration. All ten quiz items have a single documented answer; responses are retained at item level. The Chinese game end-condition key follows the detailed countdown rule rather than the publisher product blurb's abbreviated description.

See `IMAGE_PROMPTS.md` and `TILE_IMAGE_PROMPTS.md` for generation prompts and `RESEARCHER_CHECKLIST.md` for required material reviews.


The full-board orientation added later on 29 November appears before the Portuguese game walkthrough. It uses separate English and Simplified Chinese generated images with A/B/C area callouts, a score-track label and complete visible board edges. Definitions explain temporary pattern lines, permanent wall placements and penalized floor pieces. Captions distinguish flat printed colors from placed tiles. Instructional labels in future generated images require both language versions; brand names and numeral-only diagrams may be shared.


## Chinese game illustrated update · 29 November 2026

Version `stimuli-6-dragon-walkthrough-draft` replaces the displayed six text sections/two standalone examples with a full play-area guide and six numbered image cards. Seven new saved assets include two language-specific overview variants and five numeral-only diagrams shared across languages. The existing exact-pair scene is retained in card 2 and in the unchanged trial. Original sections/examples remain in versioned JSON as reference, but are not duplicated in the participant lesson. Portuguese game remains stimulus version 5.

Official English rules pp.3, 5–7 and 9 were rechecked, including the printed scoring diagram: 4/5/6/7/8 tiles yield 2/3/5/6/8 points and each tile beyond 8 adds 1. Cards distinguish identical symbols when picking from same type when consolidating; explain first-pick highest-floor availability, the mutually exclusive actions, legal face-down supports, mandatory full-group flipping, immediate shrine building, limited personal shrine supply and end-game height scoring. Countdown tokens are worth 2 each and ground-floor-only availability does not itself end the game. Quiz keys remain unchanged.

New images were inspected for counts and teaching states. The unused shrine in the action image was moved off-grid into personal supply before inclusion. Decorations, tile proportions and VP-token shapes are approximate AI renderings; the overview is an orientation scene, not an exact legal starting layout or component inventory. The rules and captions, rather than generated decorative details, define the task. Both games now use the same card layout, but reading time, image quantity and instructional equivalence still need pilot review.
