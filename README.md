# aum-assets

Free-licensed downloads for **Aum**, Ricky's Android looper. Public so the app
can download them; the app's code lives elsewhere. Nothing here is copyrighted
"all rights reserved" music.

| Release | What | Licence |
|---|---|---|
| `soundfont-gugs-2.0.3` | GeneralUser GS SoundFont (real instruments), mirrored as its licence asks | GeneralUser GS License v2.0 (S. Christian Collins) |
| `starters-v1` | Starter songs by genre, each split into instruments (drums, bass, guitar, piano, other) | Per song, see `CREDITS.md` in the release: CC BY, CC BY-SA, CC0, and some CC BY-NC(-SA) marked NC |

## Rules

- Only licences that allow changes: CC0, CC BY, CC BY-SA, and NonCommercial
  ones (CC BY-NC, CC BY-NC-SA, Sampling+) **tagged NC**. Never NoDerivatives,
  never "all rights reserved", never chart songs, leaks or "free stems" of
  label releases.
- Every song keeps its credit (title, artist, source page, licence + link).
  The split layers and trims are adaptations, shared under the same licence
  as the original (required for BY-SA / BY-NC-SA).
- NC songs are for personal, non-commercial use only. If Aum is ever sold,
  drop them (`nc: true` in `starters.json`).

## How the starter pack is built

`starters.yml` (run by hand): `tools/pick.py` chooses tracks by genre from
Kevin MacLeod's catalogue (incompetech.com, CC BY 4.0), ccMixter's open API
(instrumentals, allowed licences only) and Nine Inch Nails' *Ghosts I–IV*
(archive.org, CC BY-NC-SA 3.0). Each is trimmed to 3 minutes, split into six
layers with Aum's own stem-server image (Demucs htdemucs_6s), encoded to AAC
and published with `starters.json` and `CREDITS.md`.
