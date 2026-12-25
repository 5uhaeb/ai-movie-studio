# Checkpoint

**Status: AWAITING_CHARACTER_REFERENCE_APPROVAL**

- Phase 1: APPROVED by the director at commit `7be881f47ab5058dcc0199dac55dfec570eed3e6`.
- Phase 2: text preparation complete. Eight full-body references received and reviewed in `production/reference-review.md`; a second batch added Rygor (approved) and the images for K'darr's two forms; a third added K'rolak's five mask stages.
- Teaser trailer made at the director's request: `exports/kron-teaser-trailer-v1.mp4` (local, not in Git), rebuilt from `production/trailer/`. It is animated from the supplied stills and is not Episode 1 footage. See `production/trailer/README.md`.
- No Episode 1 shot has been generated, no job submitted and nothing spent. Phase 3 has not started. Work is on `claude/kron-ep01-phase1` only: not merged, no pull request.

## Phase 2 text files

- `prompts/shot_01.txt` to `shot_12.txt`: paste-ready prompts, exported from `shotlist.json`.
- `prompts/shot_05_split_optional.txt`: optional two-segment fallback, 4.5s + 4.5s.
- `bible/char_refs.txt`: 85 separate reference prompts (12 characters, one of them in two forms, 10 weapons and objects, 10 environment plates) and the decision list. All are usable as written.

## Director decisions

- Faces: option A for Jake, Adrian, Ji-ho, Rudrani and Marcus. Marcus is a Black man. Applied to the bible, `char_refs.txt` and shots 07–11.
- K'rolak has a new look with a violet-lit helm that closes at the end of shot 01, plus a cannon and shield. It replaces the featureless helm. Approved.
- K'darr has two forms: long-haired mask by default; skull true form for one frame in shot 03 and from 4.5s in shot 05. The black-orb scepter from the approved direction is adopted.
- K'darr's mask has a less human face, long black hair and robes that fade into shadow. Applied to the bible, `char_refs.txt` and shots 03, 04 and 05.
- Rygor's look is approved from the supplied image; the bible, `char_refs.txt` and shot 01 now match it.
- KRON's face is more human than lion. Applied to the bible, `char_refs.txt` and shots 03, 04, 05, 06 and 11.
- All [NEW] design proposals approved: KRON's vein map, height order, proportions, costume details, color values and weapon details. Applied to the bible, `char_refs.txt` and the shot prompts.
- Weapons redesigned from the director's notes on 2026-12-25, repainted from the director's own art after the first version was rejected as goofy: sword 1.35 m (twisted gold and dark red handle, lava inside the handle only, plain faceted pommel, no lion, silver blade that smokes when it first appears); twin blade 1.24 m on a ring that spins like a fan; two matching hammers 1.20 m; heavy trident 2.30 m; slim javelin 2.40 m. The exact lengths are proposals. The size chart uses the heights in `bible/reference/chatgpt-master-prompt.md`: Jake 5'9" out of armour, the others estimated from him. Applied to the bible, `char_refs.txt`, script and shots 07-11.
- The six hero key frames were edited locally with FLUX.2 klein (see `production/trailer/README.md`): new weapons, Seoul and Hyderabad in daylight, two hammers, headlights off. Saved in `exports/keyframes/`, not in Git. Waiting for the director's approval.
- Light follows each place's local time. Seoul and Hyderabad are in morning light; the car in shot 10 has its headlights off. Prompts for making the same key frame corrections in another image tool are in `production/keyframe-corrections.md`.
- The 20-second scene render was stopped by the director at 32 of 473 frames. It uses the old weapons; do not resume it until the designs are settled.

## Phase 2 corrections

- Shot 03 now describes a one-frame impact accent inside a 12-frame reaction hold at 24fps. Its duration is still 9s.
- "02:00 UTC" confirmed as the only caption, unchanged.
- Shots 05 and 10 still say "one held impact frame" inside a one-second beat. Left as approved; the director may want the same precision there.

## Completed files

- `bible/continuity.md`: locks, geography, time and power canon
- `script.md`: timecoded screenplay
- `shotlist.json`: 12 shots, the editorial source of truth
- `movie.json`: derived from `shotlist.json`; every asset is null
- `production/brief.md`, `production/asset-register.csv` (header only), `production/checkpoint.md`
- `production/validate_plan.py`: rebuilds `movie.json` and `prompts/`, and checks the plan
- `.gitkeep` files in `prompts/`, `raw_clips/`, `audio/` and `exports/` folders
- Repository `.gitignore`: added rules for this project only

## Validation results

- `python movie.py validate`: pass, "Valid manifest: 12 shots".
- `python movie.py status`: 98 seconds, 12 shots, 12 missing assets (expected).
- `python .../production/validate_plan.py`: pass. Covers JSON, IDs, fields, durations, beats, locks, power colors, shared pulse, caption, morning wording, betrayal order, dialogue timing, `movie.json` sync and runtime. Also covers the exported prompts and the shot 05 split. Eighteen deliberately broken plans were all rejected.
- Existing repository tests: 5 of 5 pass.
- These checks test the plan, not how a video model will respond to it.

## Runtime

98.0 narrative + 2.5 title + 3.5 credits − 1.0 dissolve overlap = **103.0 seconds** (2,472 frames).

## Revision 2 (director's notes)

1. Shots 03–05: KRON deflects the scepter and never holds it. K'darr's hand stays on it throughout, planted in the ash, until he draws it out to strike.
2. Shot 09: Ji-ho releases a secure rope to catch an anonymous, faceless training partner; the wind cushions both.
3. Shots 07–11: identical light/sound pulse in the first half second. Only shot 07 has the "02:00 UTC" caption, added in post.
4. Shots 09–10: an unnatural shadow crosses morning light, which returns at the end.
5. Shot 05: child gone by 4.5s, strike at 6s, no dialogue. Extended from 8s to 9s.
6. Dialogue: K'darr's line moved off screen to shot 06, extended from 9s to 10s. No line needs lip sync.
7. Unresolved design choices are listed below, in the bible and in `shotlist.json`.

## Proposed canon and creative assumptions

1. Power colors as in the brief. Rudrani's element is force/earth; Marcus's is light.
2. The title card follows the cold open, after shot 02.
3. The flagship is K'darr's, and K'rolak guards Jioraa's door.
4. KRON fights unarmed. His veins go dark and his mane falls still when he dies.
5. Supporting design details and clothing marked [PROPOSED] in the bible.
6. The five behavioral choices and all dialogue.
7. The London vision of KRON appears in the rain-streaked glass door.

## PENDING DECISIONS

- **Vale Estate's location.**
- **Voice casting.**
- **End-credit names.**

These do not block saving Phase 1. **Character references must be approved before any narrative clip is generated.**

## Known risks

- The YouTube reference has not been watched. Only its title and channel were accessible.
- Clip lengths, prompt-length limits and content rules in Higgsfield/Seedance were not checked.
- Shot 05 is the likeliest to be refused or to need several takes: a crying child, a non-graphic strike and six beats in 9s. The skull reveal adds to its load, so generating it in the two prepared segments, split at 4.5s, is now recommended.
- Shots 03, 06, 09 and 10 are also demanding in one take.

## Next action after approval

1. Director corrects K'darr's masked (v3) and true-form (v4) images.
2. Director corrects the other full-body images using `production/reference-review.md` (Jake, Adrian, Ji-ho, Rudrani, Marcus, Jioraa, and KRON's face and veins).
3. Director generates the remaining character references, starting with each FACE image, and approves them.
4. Only then are narrative clips generated. Phase 3 needs separate approval.

## Trailer v2 (2026-12-24)

In progress. All 17 real 3D models are made, in the director's new suit colours; see `trailer/README.md`. The director chose a free 20 second scene first. It is rigged, animated and mixed (`scene3d.py`, `finish3d.py`, `mix_scene.py`); its final render was stopped by the director on 2026-12-25 with 32 of 473 frames done. Trailer v1 is unchanged.

Twelve new model sheets arrived on 2026-12-25: `bible/model-sheets/`. Its README lists where they differ from earlier decisions. Waiting for the director to settle those before any model is changed.

## Scene-still references (2026-12-25)

Added `bible/reference/`: height lineup, weapon sheet and ChatGPT master prompt, built from the model sheets. The heights in that prompt are the director's latest and differ from the older order in `bible/char_refs.txt`, which is unchanged. No scene stills from this prompt have been generated or reviewed yet.

That prompt and `bible/reference/weapon-sheet.jpg` still show the weapons from before the 2026-12-25 redesign (one hammer, amber sword, twin blade without its ring). They need the director's go-ahead to update.
