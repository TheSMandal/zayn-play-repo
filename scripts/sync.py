#!/usr/bin/env python3
"""Sync Samim's curated plugin list from the two source repos.

Reads the CNC and Phisher plugins.json files, picks ONLY Samim's 13 chosen
plugins, and rewrites plugins.json with the LATEST version, URL, fileHash
and fileSize from the sources.

Each pick is (source, internalName): the source matters because the same
internalName can exist in BOTH repos with different versions — e.g.
MovieBoxProvider is v55 in CNC (Samim's pick, ON) and v45 in Phisher (OFF).
Only the designated source's entry is ever taken.

Run by .github/workflows/sync-manifest.yml every day + on demand.
Safe to run repeatedly: if nothing changed, plugins.json is byte-identical
and no commit is made.

Sources:
  CNC:     https://raw.githubusercontent.com/NivinCNC/CNCVerse-Cloud-Stream-Extension/builds/plugins.json
  Phisher: https://raw.githubusercontent.com/phisher98/cloudstream-extensions-phisher/refs/heads/builds/plugins.json
"""

import json
import sys
import urllib.request

SOURCES = {
    "cnc": "https://raw.githubusercontent.com/NivinCNC/CNCVerse-Cloud-Stream-Extension/builds/plugins.json",
    "phisher": "https://raw.githubusercontent.com/phisher98/cloudstream-extensions-phisher/refs/heads/builds/plugins.json",
}

# Samim's picks, in manifest order: (source, internalName).
PICKS = [
    # CNC Repo (7)
    ("cnc", "CastleTvProvider"),
    ("cnc", "CNC Verse"),
    ("cnc", "MLSBDProvider"),
    ("cnc", "MovieBoxProvider"),  # v55 in CNC; Phisher has a DIFFERENT v45 — do not take that one
    ("cnc", "MovieBoxProviderIN"),
    ("cnc", "MovieLinkBDProvider"),
    ("cnc", "VegaMoviesProvider"),
    # Phisher Repo (6)
    ("phisher", "AllMovieLandProvider"),
    ("phisher", "DudeFilms"),
    ("phisher", "FourKHDHub"),
    ("phisher", "HDhub4u"),
    ("phisher", "Movies4u"),
    ("phisher", "UHDmoviesProvider"),
]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "zayn-play-repo-sync/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main():
    old = {}
    try:
        with open("plugins.json", encoding="utf-8") as f:
            for p in json.load(f):
                # the file holds at most one entry per internalName
                old[p["internalName"]] = p.get("version")
    except FileNotFoundError:
        pass

    by_source = {}
    for key, url in SOURCES.items():
        data = fetch(url)
        plugs = data if isinstance(data, list) else data.get("plugins", [])
        by_source[key] = {p.get("internalName"): p for p in plugs}

    selected = []
    missing = []
    for source, name in PICKS:
        entry = by_source[source].get(name)
        if entry is None:
            missing.append(f"{source}:{name}")
            continue
        entry = dict(entry)
        entry["_source"] = source  # provenance marker, stripped before write
        selected.append(entry)

    if missing:
        print("ERROR: picks missing from sources:", missing, file=sys.stderr)
        sys.exit(1)

    # Keep exactly the pick order so diffs stay readable.
    order = {pick: i for i, pick in enumerate(PICKS)}
    selected.sort(key=lambda p: order[(p["_source"], p["internalName"])])

    for p in selected:
        p.pop("_source", None)

    with open("plugins.json", "w", encoding="utf-8") as f:
        json.dump(selected, f, ensure_ascii=False, indent=2)
        f.write("\n")

    for (source, name), p in zip(PICKS, selected):
        ver = p.get("version")
        prev = old.get(name)
        flag = "" if prev == ver else f"  (was v{prev})" if prev is not None else "  (new)"
        print(f"{source}:{name} v{ver}{flag}")
    print(f"OK: {len(selected)} plugins written to plugins.json")


if __name__ == "__main__":
    main()
