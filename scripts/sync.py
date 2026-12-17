#!/usr/bin/env python3
"""Sync Samim's curated plugin list from the two source repos.

Reads the CNC and Phisher plugins.json files, picks ONLY Samim's 18 chosen
plugins, and rewrites plugins.json with the LATEST version, URL, fileHash
and fileSize from the sources. Custom iconUrls (CUSTOM_ICONS, hosted in
this repo's icons/ folder), the pick order below, and the MovieBoxIN and
UHDmoviesProvider exclusions are preserved on every sync.

Each pick is (source, internalName): the source matters because the same
internalName can exist in BOTH repos with different versions.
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
    ("cnc", "CastleTvProvider"),
    ("cnc", "SonyLIVProvider"),
    ("cnc", "CNC Verse"),
    ("phisher", "MovieBoxProvider"),  # Phisher source (Samim switched from CNC)
    ("phisher", "FourKHDHub"),
    ("phisher", "HDhub4u"),
    ("cnc", "MLSBDProvider"),
    ("phisher", "AllMovieLandProvider"),
    ("phisher", "Movies4u"),
    ("cnc", "VegaMoviesProvider"),
    ("cnc", "MovieLinkBDProvider"),
    ("phisher", "DudeFilms"),
    ("phisher", "BanglaPlex"),
    ("phisher", "Cinefreak"),
    ("phisher", "IStreamFlare"),
    ("phisher", "MoviesDrive"),
    ("phisher", "MultiMoviesProvider"),
    ("phisher", "StreamPlay"),
]

# Samim's approved high-quality provider icons, hosted in this repo under
# icons/ (512x512 PNG). These ALWAYS win over the upstream iconUrl, so the
# daily sync can never revert them to the low-quality source icons.
CUSTOM_ICONS = {
    "CastleTvProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/CastleTvProvider.png",
    "SonyLIVProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/SonyLIVProvider.png",
    "CNC Verse": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/CNC-Verse.png",
    "MovieBoxProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MovieBoxProvider.png",
    "FourKHDHub": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/FourKHDHub.png",
    "HDhub4u": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/HDhub4u.png",
    "MLSBDProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MLSBDProvider.png",
    "AllMovieLandProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/AllMovieLandProvider.png",
    "Movies4u": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/Movies4u.png",
    "VegaMoviesProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/VegaMoviesProvider.png",
    "MovieLinkBDProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MovieLinkBDProvider.png",
    "DudeFilms": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/DudeFilms.png",
    "BanglaPlex": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/BanglaPlex.png",
    "Cinefreak": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/Cinefreak.png",
    "IStreamFlare": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/IStreamFlare.png",
    "MoviesDrive": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MoviesDrive.png",
    "MultiMoviesProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MultiMoviesProvider.png",
    "StreamPlay": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/StreamPlay.png",
}

# Never include these, even if a source repo lists them or PICKS is edited:
# MovieBoxIN is a duplicate variant Samim explicitly excluded (his pick is
# the Phisher MovieBoxProvider above). UHDmoviesProvider was explicitly
# removed by Samim and must never be re-added by the daily auto-sync.
EXCLUDED = {"MovieBoxIN", "UHDmoviesProvider"}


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
        if name in EXCLUDED:
            print(f"ERROR: excluded plugin in PICKS: {name}", file=sys.stderr)
            sys.exit(1)
        entry = by_source[source].get(name)
        if entry is None:
            missing.append(f"{source}:{name}")
            continue
        entry = dict(entry)
        # Approved custom icon always overrides the upstream iconUrl.
        if name in CUSTOM_ICONS:
            entry["iconUrl"] = CUSTOM_ICONS[name]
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
        if p.get("internalName") in EXCLUDED:
            print(f"ERROR: excluded plugin selected: {p['internalName']}", file=sys.stderr)
            sys.exit(1)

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
