# Shot manifest and review

`movie.json` contains title, style, width, height, fps and a nonempty shots array.
Each shot needs a unique alphanumeric/underscore/hyphen `id`, `duration` in seconds (0 < duration ≤ 120), `description`, `prompt`, and nullable `asset`.
Asset paths must resolve inside the project. Supported: PNG, JPEG, WebP, MP4, MOV, MKV. Relative paths are resolved against the project folder, regardless of your working directory. Dimensions must be even. Frame rate is an integer from 1 to 60.

Keep screenplay dialogue and performance notes in production/screenplay.md. Add style.md for palette, rendering treatment, lenses, lighting and environment rules. Add shot-notes.md for camera motion, action beats, first/last frame requirements, dialogue cues and continuity checks. Prompt edits do not silently regenerate assets; mark affected shots for regeneration in checkpoint.md.

## Review before final delivery

- No placeholders, missing assets or unexplained frozen tails.
- Character identity, costumes, hands, faces, props and environment match references.
- Screen direction, eyelines and action match across cuts.
- No unintended text, watermarks, flicker or morphing.
- Timing supports the story and requested runtime.
- Audio, if requested, is supplied and separately checked for sync and clipping.
- Export checked with ffprobe and watched from start to finish.
- Asset origins and permissions recorded; no credentials committed.

## Next engineering steps

The baseline supports manual import. Add a specific video provider only after selecting it with the user and verifying its official API. Keep provider adapters separate from manifest validation and rendering. Preserve job IDs, input prompts, references, output paths, retry state and estimated cost; never auto-resubmit a job whose completion is uncertain.
