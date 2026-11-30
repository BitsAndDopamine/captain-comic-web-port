# Remastered title, story, ending and startup text pages

Scope (user choices): **SYS000 title, SYS001 story, SYS002 ending**, the **legend (SYS004)** and the
**startup notice / registration pages**. Active screen masters remain git-ignored; the
owner has a complete external backup because image generation is not deterministic.

Decisions: painted comic-cover logo for the title; story/ending lettering **typeset from the original
glyphs** (never painted by a model, so the wording is guaranteed); **starfield only** behind the text
(no planets, ships or characters: nothing new is added); notice/registration restyled as an amber
terminal. Original mode is unchanged.

## How the screens are built (`tools/remastered_screens.py`)

- **Title:** `title_logo.png` (painted on a white matte) -> `matte_logo()` removes the border matte and
  the enclosed letter counters / line gaps (pockets ringed by the red/black outline) but keeps glossy
  highlights (ringed by the green face); the slow flood fill is cached next to the master as
  `.matte_<hash>.npy`. The logo is registered into the original title box (`TITLE_BOX`), drop-shadowed
  and laid over `space_backdrop_title.png`.
- **Story and ending:** the original glyph pixels are split into the light-green *face* (palette 10)
  and the dark-green *plate* (palette 2), each 4x enlarged and smoothed (Gaussian + smoothstep), then
  finished with a vertical gradient per text line, upper-left bevel, ink outline and a green glow. Every
  letter stays exactly where the original draws it. Backdrop: `space_backdrop_a.png` (the ending uses it
  mirrored).
- **Reveal:** the five DOS palette steps (dark grey, light grey, white, colours) are reproduced by
  `grade()` / `STYLES`. Steps identical to the finished screen share one image (story/ending step 3 and
  every step 4); the rest are separate files.
- **Format:** these 13 opaque images are lossy **WebP** (quality 92, about 3 MB together; as PNG the
  noisy nebula would add about 17 MB to the eager startup load). The manifest accepts `.png` or `.webp`
  paths under `assets/remastered/` only.
- Missing masters -> `screen()` returns None and the exporter keeps the original-derived screens.

## Legend (SYS004)

No new painting and no model call. `remastered_screens.legend_screen(icon_tile)` composes the page from
existing pieces: `space_backdrop_a.png` mirrored (the same backdrop the ending uses), the **original label
glyphs** (light-green pixels outside the 24 icon boxes) typeset with the story's green style, and the same
HD frames used in play for the 10 items and 14 enemies. Icons sit exactly where the original draws them
(`LEGEND_ICONS`, found by matching the original sprite pixels; the test re-checks every one at >85 %).
GLOBE's legend frame is the sparkling one (frame 1). The legend font has 1-pixel strokes and 1-pixel counters,
so `typeset(..., fine=True)` uses a tighter smoothing than the story. Output is one opaque WebP,
`sys/SYS004.webp`, not part of the palette reveal. Its wording is the original's ("Teleport Wand",
"Beach Ball", "F.W. Bros." ...).

## Masters

All three use the tool-selected **`openai/gpt-image-2.6-flare`**.

| File | Job | sha256 (16) |
|---|---|---|
| `local-art/remastered/screens/title_logo.png` (1758x895) | `image_2241839f100135dtimLT9uozWR` | `4d02c8f7ca519a6c` |
| `local-art/remastered/screens/space_backdrop_a.png` (1586x992) | `image_2241844470019nrdhK1CBkIPQr` | `66dfce7ffa6d4e0d` |
| `local-art/remastered/screens/space_backdrop_title.png` (1586x992) | `image_224184b3a001E4SoH4lFeSG3C7` | `138a3c2b7ba27c2a` |

The active masters are retained once under `local-art/remastered/screens/`; the
owner's external backup preserves the pre-cleanup folder.

### 1. Title logo

Inputs in order: `title_guide.png` (the original SYS000 enlarged 4x, nearest-neighbour), then
`forest_cover/cover_reference.jpg`.

```text
Create a NEW painted game-title LOGO for "The Adventures of Captain Comic", a re-imagining of the pixel title in reference image 1 in the late-1980s comic-cover style of reference image 2 (airbrushed, glossy, bold inks). Keep the SAME wording, stacking and colour scheme as reference 1: a small top line "THE ADVENTURES OF", then a larger line "CAPTAIN", then a huge line "COMIC" directly beneath, all centred, nested tightly like one logo block, overall about 2:1 wide. Letters are chunky, rounded, heroic block capitals filled with bright glossy GREEN with airbrushed light-green highlights and a darker green shade at the lower edge, each letter wrapped in a thick bold RED outline plus a short red drop-shadow to the lower right, with a thin black ink line outside the red. The word COMIC is clearly the largest. Spell the text EXACTLY: THE ADVENTURES OF / CAPTAIN / COMIC. No other words, no tagline, no numerals, no stars, no planets, no characters, no scenery, no logo marks. Isolated on a flat pure WHITE background (#FFFFFF) with no glow, no cast shadow on the background and no gradient behind it. Logo fills most of the frame width with small clean margins.
```

### 2. Story / ending backdrop (`space_backdrop_a.png`)

```text
Paint a deep-space STARFIELD backdrop for a 1980s sci-fi comic game screen, landscape 8:5. Near-black midnight-blue space (about #04061a to #0a0e2a) with hundreds of crisp tiny stars of varied brightness and size, a few brighter stars with soft glow and small four-point cross flares, and very faint, very dark nebula veils in indigo, deep teal and a hint of magenta kept low-contrast and only in the corners and edges. The central area must stay very dark, quiet and nearly uniform because bright text will be laid over it. Painterly airbrushed comic-cover look, rich but subtle. Absolutely NO planets, moons, ships, characters, text, letters, logos, borders or frames.
```

### 3. Title backdrop (`space_backdrop_title.png`)

```text
Paint a deep-space STARFIELD backdrop for a 1980s sci-fi comic game title screen, landscape 8:5. Near-black midnight-blue space with hundreds of crisp tiny stars of varied brightness, several brighter glowing stars with soft four-point cross flares, and a rich but dark painterly nebula glow in deep violet, indigo and teal drifting across the lower half and the upper corners, airbrushed comic-cover style. The middle band of the image, where a large logo will sit, should be somewhat darker and calmer than the edges. Absolutely NO planets, moons, ships, characters, text, letters, logos, borders or frames.
```

## Startup notice and registration pages

The wording is unchanged (it is the EXE text in `startup.json`). In Remastered the `#startup-text`
panel becomes amber **VT323** text on a recessed dark screen inside the grey plastic bezel
(`web/presentation.css`, rules at the end). The notice is 24 lines and the registration page 25, both
78 columns, and both fit without scrolling.

**Font rule (user requirement):** never link fonts or stylesheets from another site. Any font is copied
into the project (`web/fonts/`, with its licence file) and referenced by a relative `@font-face` URL.
VT323 is SIL OFL 1.1: `web/fonts/VT323-Regular.ttf` and `web/fonts/OFL.txt` (from
<https://github.com/google/fonts/tree/main/ofl/vt323>, downloaded once and committed, not fetched at
runtime). It is only downloaded by the browser when a Remastered rule uses it. `tests/test_remastered_screens.py`
checks that no remote font/stylesheet reference appears and that every `@font-face` file exists.

## Tests

`python3 -m unittest tests.test_remastered_screens` (matte, reveal grading, lettering stays on the
original glyphs, logo placement, pack manifest, bundled font) and `node --test tests/test_remastered.mjs`
(WebP accepted, other extensions and remote URLs rejected, shared images).
