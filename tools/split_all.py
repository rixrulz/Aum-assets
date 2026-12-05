"""Split every trimmed song in a genre folder into six layers.

Runs inside Aum's public stem-server image (ghcr.io/rixrulz/aum-stems), which
has Demucs and the htdemucs_6s weights baked in:
  docker run --rm -v $PWD/tools:/tools -v $PWD/work:/work ghcr.io/rixrulz/aum-stems:main \
      python /tools/split_all.py /work/<genre>
For each <id>/clip.wav it writes <id>/stems/<layer>.flac and <id>/stems/report.json.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, "/srv")   # the server's app package

from app.separator import DemucsSeparator  # noqa: E402


def main() -> int:
    root = Path(sys.argv[1])
    sep = DemucsSeparator(preload=())
    picks = json.loads((root / "picks.json").read_text())
    done = 0
    for p in picks:
        d = root / p["id"]
        clip = d / "clip.wav"
        if not clip.exists():
            continue
        out = d / "stems"
        out.mkdir(exist_ok=True)
        t = time.time()
        try:
            names = sep.separate(clip, out, "6", lambda _p: None, quality="best")
            print(f"{p['id']}: {names} in {time.time() - t:.0f}s", flush=True)
            done += 1
        except Exception as e:  # noqa: BLE001
            print(f"{p['id']}: split failed ({e})", flush=True)
    return 0 if done else 1


if __name__ == "__main__":
    sys.exit(main())
