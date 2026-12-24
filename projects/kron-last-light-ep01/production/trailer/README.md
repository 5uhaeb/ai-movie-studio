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
