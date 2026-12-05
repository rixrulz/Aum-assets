"""Collect split genres into the release: starters.json, CREDITS.md, upload list.

Usage: python tools/package.py WORK_DIR OUT_DIR
Expects WORK_DIR/<genre>/picks.json and, per song, full.m4a + stems/<layer>.m4a
+ stems/report.json. Drops a "vocals" layer that the split flagged as faint
(these are instrumentals); other faint layers are kept and flagged.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ORDER = ["drums", "bass", "guitar", "piano", "other", "vocals"]


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout.strip()
    try:
        return round(float(out), 2)
    except ValueError:
        return 0.0


def main() -> int:
    work, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    songs = []
    for picks in sorted(work.glob("*/picks.json")):
        for p in json.loads(picks.read_text()):
            d = picks.parent / p["id"]
            full = d / "full.m4a"
            rep_file = d / "stems" / "report.json"
            if not full.exists() or not rep_file.exists():
                print(f"skip {p['id']}: not split")
                continue
            rep = json.loads(rep_file.read_text()).get("stems", {})
            stems, faint = [], []
            for layer in ORDER:
                f = d / "stems" / f"{layer}.m4a"
                if not f.exists():
                    continue
                is_faint = bool(rep.get(layer, {}).get("faint"))
                if layer == "vocals" and is_faint:
                    continue
                shutil.copy(f, out / f"{p['id']}.{layer}.m4a")
                stems.append(layer)
                if is_faint:
                    faint.append(layer)
            shutil.copy(full, out / f"{p['id']}.m4a")
            songs.append({k: p[k] for k in ("id", "title", "artist", "genre", "license", "licenseUrl", "nc", "source", "credit")}
                         | {"file": f"{p['id']}.m4a", "stems": stems, "faint": faint, "durationSec": duration(full)})
    if not songs:
        print("no songs")
        return 1
    (out / "starters.json").write_text(json.dumps({"version": 1, "songs": songs}, indent=1, ensure_ascii=False))
    lines = ["# Credits: Aum starter songs", "",
             "Each song is trimmed to about 3 minutes and split into instrument layers by Aum. "
             "These are adaptations, shared under the same licence as the original. "
             "NC = NonCommercial: personal use only.", ""]
    for s in songs:
        lines.append(f"- {s['credit']}{' (NC)' if s['nc'] else ''}. Source: {s['source']} · Licence: {s['licenseUrl']}")
    (out / "CREDITS.md").write_text("\n".join(lines) + "\n")
    print(f"{len(songs)} songs packaged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
