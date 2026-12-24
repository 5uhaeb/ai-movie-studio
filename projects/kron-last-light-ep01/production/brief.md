# Production brief

- **Title:** KRON: The Last Light, Episode 1, "The Graveyard World"
- **Format:** Mythic cosmic sci-fi anime teaser / condensed pilot
- **Delivery:** 1920×1080, 16:9, constant 24fps. Allowed 90–120 seconds; planned 101.0 seconds.
- **Logline:** On a dead planet beneath a split moon, the lion-faced warrior KRON sacrifices his life to keep five elemental powers from the conqueror K'darr, scattering them to Earth, where five strangers wake at 02:00 UTC holding weapons that chose them for who they are.
- **Style:** Modern crisp 2D anime. See `bible/continuity.md`. This overrides the starter's 15–30 second, 3D-style default.
- **Theme:** Mercy costs KRON his life. Each person chosen repeats a piece of it.
- **Audio, later phase:** Near-silent cosmic presence, stark pauses before strikes, sparse grounded dialogue, restrained low strings and synth.
- **Generation:** Manual, by the director, in Higgsfield Cinema Studio / Seedance. No jobs are submitted from this repository.
- **Budget authorized so far:** None.

## Plan ownership

`shotlist.json` is the only file to edit for shot changes. `movie.json` is derived from it:

```bash
python projects/kron-last-light-ep01/production/validate_plan.py --sync
```

## Visual reference

https://www.youtube.com/watch?v=BwVG_n9-jz4 is a guide to pacing, composition and animation quality only; no shots or characters are to be copied. **It has not been watched.** Phase 1 could confirm only its title and channel ("KÖK BÖRÜ - Higgsfield Animation Short Film 2026 - Official Teaser Trailer", Higgsfield AI); the footage was not accessible, so the plan follows the written direction alone.

## Tool limits

The current `movie.py` makes silent, hard-cut assemblies. It has no dissolves, title cards, audio mixing or mastering; those are Phase 3 work.
