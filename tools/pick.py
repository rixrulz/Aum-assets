"""Choose starter songs for one genre and download them.

Sources (licences checked per track):
  - Kevin MacLeod, incompetech.com: everything CC BY 4.0
  - ccMixter open query API: instrumentals; only licences that allow changes
  - Nine Inch Nails, Ghosts I-IV on archive.org: CC BY-NC-SA 3.0 US (tagged NC)

Usage: python tools/pick.py GENRE OUTDIR
Writes OUTDIR/picks.json and OUTDIR/<id>/src.<ext>. Standard library only.
"""
from __future__ import annotations

import http.client
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

# ccMixter sends a very long response header line; raise http.client's 64 KB cap.
http.client._MAXLINE = 4 * 1024 * 1024  # type: ignore[attr-defined]

UA = {"User-Agent": "aum-assets starter builder (github.com/rixrulz/aum-assets)"}

# Words that place an incompetech piece in a genre (title, feel, instruments, description).
KEYWORDS = {
    "house": ["electronic", "electro", "house", "dance", "techno", "synth", "edm", "disco", "club"],
    "hiphop": ["hip hop", "hip-hop", "hiphop", "funk", "groove", "lo-fi", "lofi", "boom", "urban", "rap"],
    "pop": ["rock", "pop", "guitar", "upbeat", "indie", "bright", "anthem"],
    "world": ["sitar", "tabla", "india", "indian", "world", "middle east", "arabic", "eastern", "bansuri", "raga"],
}
CC_TAGS = {"house": "house", "hiphop": "hip_hop", "pop": "pop", "world": "world"}
PER_SOURCE = {"incompetech": 4, "ccmixter": 3}
# NIN Ghosts tracks (by number) for the electronic shelf.
NIN = {"house": ["34", "19", "2"]}


def get(url: str, tries: int = 3) -> bytes:
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            print(f"  retry {url}: {e}")
            time.sleep(3 * (i + 1))
    raise RuntimeError("unreachable")


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "song"


def licence(url: str) -> tuple[str, bool] | None:
    """(short name, NC?) for licences that allow changes; None otherwise."""
    u = (url or "").lower()
    if not u or "-nd" in u or "/nd/" in u:
        return None
    ver = re.search(r"/(\d\.\d)", u)
    v = f" {ver.group(1)}" if ver else ""
    if "publicdomain" in u or "/zero/" in u:
        return "CC0" + v, False
    if "sampling+" in u or "sampling-plus" in u:
        return "Sampling+" + v, True
    for key, name in (("/by-nc-sa/", "CC BY-NC-SA"), ("/by-nc/", "CC BY-NC"), ("/by-sa/", "CC BY-SA"), ("/by/", "CC BY")):
        if key in u:
            return name + v, "-nc" in key
    return None


def seconds(length) -> int:
    """'5:07', '0:05:07', '307' or 307 -> seconds; 0 if unknown."""
    try:
        if isinstance(length, (int, float)):
            return int(length)
        parts = [int(float(x)) for x in str(length).strip().split(":") if x != ""]
        total = 0
        for x in parts:
            total = total * 60 + x
        return total
    except Exception:  # noqa: BLE001
        return 0


def incompetech(genre: str, n: int) -> list[dict]:
    pieces = json.loads(get("https://incompetech.com/music/royalty-free/pieces.json"))
    if isinstance(pieces, dict):
        pieces = next((v for v in pieces.values() if isinstance(v, list)), list(pieces.values()))
    print(f"  incompetech catalogue: {len(pieces)} pieces; sample: {json.dumps(pieces[0], ensure_ascii=False)[:400]}")
    words = KEYWORDS[genre]
    scored = []
    for p in pieces:
        text = " ".join(str(p.get(k, "")) for k in ("title", "feel", "instruments", "description")).lower()
        hits = sum(1 for w in words if w in text)
        secs = seconds(str(p.get("length", "")))
        try:
            bpm = int(float(p.get("bpm") or 0))
        except ValueError:
            bpm = 0
        if hits == 0 or not (secs == 0 or 75 <= secs <= 420) or not p.get("filename"):
            continue
        score = hits * 10 + (5 if 80 <= bpm <= 140 else 0) + (3 if "drums" in text else 0)
        scored.append((score, p))
    scored.sort(key=lambda t: -t[0])
    out = []
    for _, p in scored[:n]:
        title = p["title"]
        out.append({
            "id": f"{genre}-km-{slug(title)}", "title": title, "artist": "Kevin MacLeod", "genre": genre,
            "url": "https://incompetech.com/music/royalty-free/mp3-royaltyfree/" + urllib.parse.quote(p["filename"]),
            "license": "CC BY 4.0", "licenseUrl": "https://creativecommons.org/licenses/by/4.0/", "nc": False,
            "source": "https://incompetech.com/music/royalty-free/music.html",
            "credit": f"“{title}” Kevin MacLeod (incompetech.com), licensed under Creative Commons: By Attribution 4.0",
        })
    return out


def ccmixter(genre: str, n: int) -> list[dict]:
    url = f"https://ccmixter.org/api/query?f=json&sort=rank&limit=60&tags=instrumental+{CC_TAGS[genre]}"
    items = json.loads(get(url))
    out = []
    for o in items:
        lic = licence(o.get("license_url", ""))
        if not lic:
            continue
        mp3 = next((f.get("download_url") for f in o.get("files") or [] if str(f.get("download_url", "")).lower().endswith(".mp3")), None)
        if not mp3:
            continue
        title = o.get("upload_name") or "Untitled"
        artist = o.get("user_real_name") or o.get("user_name") or "ccMixter artist"
        out.append({
            "id": f"{genre}-cc-{slug(title)}", "title": title, "artist": artist, "genre": genre,
            "url": mp3.replace("http://", "https://"), "license": lic[0], "licenseUrl": o.get("license_url"), "nc": lic[1],
            "source": o.get("file_page_url") or "https://ccmixter.org",
            "credit": f"“{title}” by {artist} (ccMixter), {lic[0]}",
        })
        if len(out) >= n:
            break
    return out


def nin(genre: str) -> list[dict]:
    want = NIN.get(genre, [])
    if not want:
        return []
    ident = "nineinchnails_ghosts_I_IV"
    meta = json.loads(get(f"https://archive.org/metadata/{ident}"))
    files = [f for f in meta.get("files", []) if str(f.get("name", "")).lower().endswith(".mp3")]
    out = []
    for num in want:
        f = next((f for f in files if re.match(rf"^(\d+[ _-])?0?{num}[ _-]", f["name"].split("/")[-1])), None)
        if not f:
            print(f"  NIN {num}: not found")
            continue
        roman = "I" if int(num) <= 9 else "II" if int(num) <= 18 else "III" if int(num) <= 27 else "IV"
        title = f"{num} Ghosts {roman}"
        out.append({
            "id": f"{genre}-nin-{num}", "title": title, "artist": "Nine Inch Nails", "genre": genre,
            "url": f"https://archive.org/download/{ident}/" + urllib.parse.quote(f["name"]),
            "license": "CC BY-NC-SA 3.0 US", "licenseUrl": "https://creativecommons.org/licenses/by-nc-sa/3.0/us/", "nc": True,
            "source": f"https://archive.org/details/{ident}",
            "credit": f"“{title}” by Nine Inch Nails (Ghosts I–IV), CC BY-NC-SA 3.0 US",
        })
    return out


def main() -> int:
    genre, outdir = sys.argv[1], Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    picks: list[dict] = []
    for name, fn in (("incompetech", lambda: incompetech(genre, PER_SOURCE["incompetech"])),
                     ("ccmixter", lambda: ccmixter(genre, PER_SOURCE["ccmixter"])),
                     ("nin", lambda: nin(genre))):
        try:
            got = fn()
            print(f"{name}: {len(got)} picks")
            picks += got
        except Exception as e:  # noqa: BLE001
            print(f"{name}: skipped ({e})")
    kept = []
    seen = set()
    for p in picks:
        if p["id"] in seen:
            continue
        seen.add(p["id"])
        d = outdir / p["id"]
        d.mkdir(exist_ok=True)
        try:
            data = get(p["url"])
            if len(data) < 100_000:
                raise ValueError(f"only {len(data)} bytes")
            (d / "src.mp3").write_bytes(data)
            kept.append(p)
            print(f"  got {p['id']} ({len(data) // 1024} KB) {p['license']}")
        except Exception as e:  # noqa: BLE001
            print(f"  skip {p['id']}: {e}")
    (outdir / "picks.json").write_text(json.dumps(kept, indent=1, ensure_ascii=False))
    print(f"{genre}: {len(kept)} songs")
    return 0 if kept else 1


if __name__ == "__main__":
    sys.exit(main())
