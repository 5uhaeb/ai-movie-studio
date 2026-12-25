# Teaser trailer

55 seconds, 1920x1080, 24fps, 2.39:1 picture inside a 16:9 frame. Characters are cut out of the supplied stills and animated in 2D; backgrounds, effects and titles are drawn in code. It contains no Episode 1 footage and no voices: on-screen lines are quoted from `script.md`.

| Bars (3.43s each) | Picture |
|---|---|
| 0-1 | Graveyard World; KRON in deep shadow, because his face is not final |
| 2-4 | Rygor; Jioraa's frozen tear; K'rolak's helm closing |
| 5-6 | K'darr and his skull form; the five lights reach Earth |
| 7-11 | Jake, Adrian, Ji-ho, Rudrani, Marcus: everyday clothes, then armor |
| 12-14 | The five together; the tear above Earth; title |

## Rebuild

Needs FFmpeg, Python with `opencv-python-headless`, `numpy` and `pillow`, the images in `bible/`, the sounds in `audio/trailer/` (sources in `asset-register.csv`), and three Google Fonts (OFL): Cinzel, Cormorant Garamond Italic, Barlow Condensed Medium.

    python sprites.py SPRITES
    python trailer.py --cache SPRITES --fonts FONTS --out picture.mp4
    python mix.py ../../audio/trailer mix.wav

`audio/trailer/sync.json` holds each sound's hit point, from the `sync.at` values in sfx-kit's `sounds.json`.

## Version 2, in progress: real 3D models

The director asked (2026-12-24) for true 3D models first, new suit colours, voices from open-source tools and film-quality visuals.

Suit colours: Jake red/gold, Adrian blue/gold, Ji-ho white/green, Marcus yellow/black, Rudrani brown/green. These replace the earlier armour colours.

1. `recolor.py` repaints the armour cut-outs from `sprites.py`.
2. `generate3d.py` turns each picture into a 3D shape with TripoSG (MIT). It runs on the CPU, about 3 to 5 minutes each.
3. `texture3d.py` paints the art onto the shape and saves a GLB. The back is not in the art: it repeats the front pattern, with hair on the head.
4. `look_test.py` lights and renders a model in Blender Cycles.
5. `voices.py` speaks the lines with Kokoro (Apache 2.0). Casting is temporary. The Jake, Adrian and Ji-ho lines are new and not approved. "The light is mine now" and "Theirs" need another take.

`models3d.py`, `render3d.py`, `trailer3d.py` and `mix3d.py` are an earlier relief-based animatic (timing, acting, lip movement, sound). It was not rendered in full. The models are not rigged yet.

All 17 models exist (2026-12-24) in `exports/models/` (not in Git). `models.csv` holds the painting settings. Seeds: 42, but 7 for `adrian_c` and `jiho_c`. The skull's smoke wisps were erased from its picture first, and it is painted with the extra `align` argument.

## Hero weapons

The weapons are painted, not modelled. `paint.py` redraws the director's own weapon art, and edits key frames, with FLUX.2 klein 4B on the CPU. `upscale.py` enlarges the result with Real-ESRGAN, `cutout.py` removes the background, and `weapon_sheet.py` makes the size chart (`chart`) and the smoke and spin test (`motion`). All need `KRON_WORK` set to the working folder.

| Tool | Licence |
|---|---|
| [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) | Apache 2.0 |
| [Real-ESRGAN, anime 6B](https://github.com/xinntao/Real-ESRGAN) | BSD 3-Clause |

A weapon takes about 2.5 minutes and a key frame about 6. The model lightens skin and hair when it brightens a scene; always compare with the original frame and restore it.

An earlier Blender version of the weapons was rejected by the director for looking goofy and has been removed. Outputs stay in `exports/`, outside Git.
