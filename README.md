# Vid-o-Claude

Short vertical history videos (TikTok / Reels / Shorts format, 1080×1920) in a
flat "silhouette + neon" animation style: one punchy line per shot, a colored
second line, a location · year header, and an original beat underneath.

## Videos

| Folder | Story | Length |
| --- | --- | --- |
| `videos/adidas-puma` | Adidas vs Puma: two brothers, one misunderstanding, one town split in two | ~70 s |

## Rules

- Every video lasts between **1:00 and 1:10** (`tools/build.sh` refuses anything else).

## Build

```bash
./tools/build.sh videos/adidas-puma
```

Needs Node + Playwright (Chromium), Python 3 with numpy and scipy, and ffmpeg.
Each scene lives in `index.html` (open it in a browser with `?t=12.5` to see any
moment). `music.py` synthesizes the soundtrack, synced to the scene cuts.

Fonts: Bebas Neue and Oswald (SIL Open Font License), in `assets/fonts`.
