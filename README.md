# AI Movie Studio

A local starter repository for making animated shorts with **Claude Code** as your writing, directing and production assistant.

Includes reusable Claude skills, character and style planning, a shot manifest, prompt export, production tracking and an FFmpeg picture assembly CLI. Python uses only the standard library. No paid APIs, model weights, cloud deployment or GitHub Actions are configured.

## Start

Install Python 3.10+, FFmpeg (including ffprobe), and Claude Code using its [official setup instructions](https://code.claude.com/docs/en/setup). Authenticate Claude Code with your own account. The starter itself needs no API keys; Claude access and external generation services may have separate costs.

```bash
python movie.py init projects/my-first-film
python movie.py validate projects/my-first-film
claude
```

Inside Claude Code:

```text
/film-plan projects/my-first-film — Make a 30-second original animated short about a tiny robot growing a star. Start with story, character bible and shot prompts. Use manual asset import and no paid services.
```

Then use `/shot-prompts projects/my-first-film`, `/film-review projects/my-first-film` and `/film-resume projects/my-first-film` as needed. Project skills follow the [Claude Code skills format](https://code.claude.com/docs/en/skills).

## Production workflow

1. Write the brief, screenplay and style/character bibles with Claude.
2. Review the shot list, camera movement, action, timing and continuity.
3. Export prompts: `python movie.py prompts projects/my-first-film`.
4. Create reference images and animated clips in your chosen authorized generation tools. This repository does **not** generate AI images or video out of the box.
5. Put your images or clips under `projects/my-first-film/assets/shots/`. Set each shot's `asset` in `movie.json` to a project-relative path such as `assets/shots/SH001.mp4`.
6. Assemble the picture, review it, and iterate. Add requested audio through Sound; use an editor for final mixing and delivery.

```bash
# Timing review: missing shots become labeled color cards.
python movie.py animatic projects/my-first-film --output projects/my-first-film/exports/animatic-v001.mp4
# Real picture: fails if any asset is missing.
python movie.py assemble projects/my-first-film --output projects/my-first-film/exports/picture-v001.mp4
python movie.py status projects/my-first-film
```

Both exports are **silent**. Images are held for the shot duration; video clips are trimmed or their final frame is held if short. Inputs are fitted with letterboxing, normalized to the project's dimensions and frame rate, and concatenated with hard cuts. This is an assembly tool; it does not provide rigging, lip sync, image-to-video generation, interpolation or a timeline UI. `animatic` is a timing placeholder until you supply storyboards. Outputs are never overwritten; use versioned filenames.

## Layout

```text
.claude/skills/       Reusable production workflows
CLAUDE.md            Persistent instructions for Claude Code
movie.py             init / validate / status / prompts / animatic / assemble
projects/            Each film has its own movie.json and production documents
tests/               Manifest and renderer checks
docs/                Shot specification and completion checklist
```

Generated media, exports, credentials and local settings are ignored by Git. Keep asset source/permission and generation settings in `production/asset-register.csv`. No project content is published automatically.

## Checks

```bash
python -m unittest discover -s tests -v
```

Renderer tests require FFmpeg and ffprobe; they skip explicitly when unavailable.

To create your private GitHub repository after authenticating GitHub CLI:

```bash
gh auth login
gh repo create ai-movie-studio --private --source=. --remote=origin --push
```
