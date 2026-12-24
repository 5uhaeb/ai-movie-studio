# Checkpoint

**Status: AWAITING_PHASE_1_APPROVAL**

Nothing has been generated, submitted, rendered or spent. Phase 1 is committed locally on branch `claude/kron-ep01-phase1`; it has not been pushed.

## Completed files

- `bible/continuity.md`: locks, geography, time and power canon
- `script.md`: timecoded screenplay
- `shotlist.json`: 12 shots, the editorial source of truth
- `movie.json`: derived from `shotlist.json`; every asset is null
- `production/brief.md`, `production/asset-register.csv` (header only), `production/checkpoint.md`
- `production/validate_plan.py`: rebuilds `movie.json` and checks the plan
- `.gitkeep` files in the empty `prompts/`, `raw_clips/`, `audio/` and `exports/` folders
- Repository `.gitignore`: added rules for this project only

## Validation results

- `python movie.py validate`: pass, "Valid manifest: 12 shots".
- `python movie.py status`: 96 seconds, 12 shots, 12 missing assets (expected).
- `python .../production/validate_plan.py`: pass. Covers JSON, IDs, fields, durations, beat timing and order, character/setting/negative locks, power colors, `movie.json` sync and runtime. Seven deliberately broken plans were all rejected.
- Existing repository tests: 5 of 5 pass.
- These checks test the plan, not how a video model will respond to it.

## Runtime

96.0 narrative + 2.5 title + 3.5 credits − 1.0 dissolve overlap = **101.0 seconds** (2,424 frames).

## Proposed canon and creative assumptions

1. Power colors as in the brief: Jake red, Adrian blue, Ji-ho green, Rudrani gold, Marcus white. Rudrani's element is force/earth; Marcus's is light.
2. A brief worldwide supernatural dimming explains the dark morning in Seoul (11:00) and Hyderabad (07:30).
3. One "02:00 UTC" super over shot 07, added in post.
4. The title card follows the cold open, after shot 02.
5. The flagship is K'darr's, and K'rolak guards Jioraa's door.
6. KRON fights unarmed. His veins go dark and his mane falls still when he dies.
7. Supporting design details marked [PROPOSED] in the bible, notably for Vaelen, Rygor, Jioraa and the child.
8. The five behavioral choices and all dialogue.
9. The London vision of KRON appears in the rain-streaked glass door.

## Missing references and decisions

- The YouTube reference has not been watched. Only its title and channel were accessible.
- No character or environment reference images exist. Skin tone, face shape and eye color of the five Earth characters are undecided.
- Vale Estate's location is undecided.
- Voice casting and end-credit names are undecided.
- Clip lengths, prompt-length limits and content rules in Higgsfield/Seedance were not checked. Shot 05 is the likeliest to be refused, because it stages a crying child and then a non-graphic strike. If so, generate it as two parts and join them at the ash dissolve.
- Shots carry three to five beats each. Shots 03, 05, 10 and 11 are the hardest to get in one take.

## Next action after approval

Phase 2: export `prompts/shot_01.txt` to `shot_12.txt` and `bible/char_refs.txt`. Do not start without explicit approval.
