#!/usr/bin/env python3
"""Sync Samim's curated plugin list from the six source repos.

Reads the CNC, Phisher, Redowan, Raghav, AllForU and Desi plugins.json files,
picks ONLY Samim's 35 chosen
plugins, and rewrites plugins.json with the LATEST version, URL, fileHash
and fileSize from the sources. Custom iconUrls (CUSTOM_ICONS, hosted in
this repo's icons/ folder), the pick order below, and the
UHDmoviesProvider, IStreamFlare, Cinefreak, VegaMoviesProvider,
CineDozeProvider and Rtally exclusions are preserved on every sync.

Each pick is (source, internalName): the source matters because the same
internalName can exist in BOTH repos with different versions.
Only the designated source's entry is ever taken.

Run by .github/workflows/sync-manifest.yml every day + on demand.
Safe to run repeatedly: if nothing changed, plugins.json is byte-identical
and no commit is made.

Sources:
  CNC:     https://raw.githubusercontent.com/NivinCNC/CNCVerse-Cloud-Stream-Extension/builds/plugins.json
  Phisher: https://raw.githubusercontent.com/phisher98/cloudstream-extensions-phisher/refs/heads/builds/plugins.json
  Redowan: https://raw.githubusercontent.com/redowan99/Redowan-CloudStream/builds/plugins.json
  Raghav:  https://raw.githubusercontent.com/KSHITIJ8473/raghav/builds/plugins.json
  AllForU: https://raw.githubusercontent.com/RVRBEAST76/allforu-repo/builds/plugins.json
  Desi:    https://raw.githubusercontent.com/Faisal0786/Desi/builds/plugins.json
"""

import hashlib
import json
import os
import re
import sys
import urllib.request

# (owner/repo, branch) per source. The branch HEAD commit is resolved
# FIRST and both the upstream plugins.json and every plugin .cs3 URL are
# pinned to that exact commit. Branch-name URLs are cacheable by the
# jsDelivr GitHub proxy (cdn.jsdelivr.net/gh/<owner>/<repo>@builds/...)
# for hours after an upstream rebuild, so the app could download the
# PREVIOUS .cs3 while the manifest already carried the new size/hash --
# 2026-12-18). A commit-pinned URL is immutable, so proxy caches can
# never serve a stale file for it, and manifest + files always come
# from the same upstream commit.
SOURCES = {
    "cnc": ("NivinCNC/CNCVerse-Cloud-Stream-Extension", "builds"),
    "phisher": ("phisher98/cloudstream-extensions-phisher", "builds"),
    "redowan": ("redowan99/Redowan-CloudStream", "builds"),
    "raghav": ("KSHITIJ8473/raghav", "builds"),
    "allforu": ("RVRBEAST76/allforu-repo", "builds"),
    "desi": ("Faisal0786/Desi", "builds"),
}

# Samim's picks, in manifest order: (source, internalName).
PICKS = [
    ("cnc", "CastleTvProvider"),
    ("cnc", "MovieBoxProviderIN"),
    ("cnc", "SonyLIVProvider"),
    ("cnc", "CNC Verse"),
    ("cnc", "MovieBoxProvider"),
    ("allforu", "MicroTV"),
    ("allforu", "HindiDrama"),
    ("phisher", "ZDKSerials"),
    ("desi", "WatchDrama"),
    ("phisher", "AllMovieLandProvider"),
    ("phisher", "FourKHDHub"),
    ("phisher", "HDhub4u"),
    ("phisher", "Movies4u"),
    ("phisher", "Hdmovie2"),
    ("cnc", "MLSBDProvider"),
    ("phisher", "BanglaPlex"),
    ("phisher", "MoviesDrive"),
    ("phisher", "MultiMoviesProvider"),
    ("phisher", "DudeFilms"),
    ("phisher", "AniVortex"),
    ("phisher", "MovieNestBD"),
    ("phisher", "StreamPlay"),
    ("cnc", "MovieLinkBDProvider"),
    ("redowan", "9kMovies"),
    ("redowan", "CineDoze"),
    ("raghav", "JustPlay"),
    ("raghav", "Play4u"),
    ("desi", "DesireMovies"),
    ("desi", "FilmFly"),
    ("desi", "India4Movies"),
    ("desi", "Joya9"),
    ("desi", "MoviesDrive"),
    ("desi", "StreamHubOne"),
    ("desi", "The Movie Flix"),
    ("desi", "vegamovies"),
]

# Samim's approved high-quality provider icons, hosted in this repo under
# icons/ (512x512 PNG). These ALWAYS win over the upstream iconUrl, so the
# daily sync can never revert them to the low-quality source icons.
CUSTOM_ICONS = {
    "CastleTvProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/CastleTvProvider.png",
    "SonyLIVProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/SonyLIVProvider.png",
    "CNC Verse": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/CNC-Verse.png",
    "MovieBoxProviderIN": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MovieBoxProvider.png",
    "FourKHDHub": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/FourKHDHub.png",
    "HDhub4u": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/HDhub4u.png",
    "MLSBDProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MLSBDProvider.png",
    "AllMovieLandProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/AllMovieLandProvider.png",
    "Movies4u": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/Movies4u.png",
    "DudeFilms": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/DudeFilms.png",
    "BanglaPlex": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/BanglaPlex.png",
    "MoviesDrive": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MoviesDrive.png",
    "MultiMoviesProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MultiMoviesProvider.png",
    "StreamPlay": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/StreamPlay.png",
    "MovieLinkBDProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MovieLinkBDProvider.png",
    "MovieNestBD": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MovieNestBD.png",
    "JustPlay": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/JustPlay.png",
    "Play4u": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/Play4u.png",
    "HindiDrama": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/HindiDrama.png",
    "MicroTV": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MicroTV.jpg",
    "MovieBoxProvider": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MovieBoxProvider.png",
    "ZDKSerials": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/ZDKSerials.png",
    "Hdmovie2": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/Hdmovie2.png",
    "AniVortex": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/AniVortex.png",
    "9kMovies": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/9kMovies.png",
    "CineDoze": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/CineDoze.png",
    "DesireMovies": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/DesireMovies.png",
    "FilmFly": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/FilmyFly.png",
    "India4Movies": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/India4Movies.png",
    "Joya9": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/Joya9Tv.png",
    "MoviesDrive Hindi": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/MoviesDriveHindi.png",
    "StreamHubOne": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/StreamHubOne.png",
    "The Movie Flix": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/TheMoviesFlix.png",
    "vegamovies": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/VegaMovies.png",
    "WatchDrama": "https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/icons/WatchDrama.png",
}

# Display/internal aliases for Desi entries. The screenshot/MainAPI names
# differ from some upstream manifest names. MoviesDrive MUST get a distinct
# internalName: the existing Phisher MoviesDrive already uses "MoviesDrive"
# in this same repo, and plugin files are stored by repo+internalName, so a
# duplicate would collide/overwrite. Its MainAPI name is "MoviesDrive Hindi".
# Desi vegamovies is distinct from excluded CNC VegaMoviesProvider.
ALIASES = {
    ("desi", "FilmFly"): {"name": "FilmyFly"},
    ("desi", "Joya9"): {"name": "Joya9Tv"},
    ("desi", "MoviesDrive"): {"name": "MoviesDrive Hindi",
                               "internalName": "MoviesDrive Hindi"},
    ("desi", "StreamHubOne"): {"name": "StreamHub One"},
    ("desi", "The Movie Flix"): {"name": "TheMoviesFlix"},
    ("desi", "vegamovies"): {"name": "VegaMovies"},
}

# Explicit MainAPI allowlist exposed by this repo. The 9kMovies .cs3
# registers extra inner APIs; Samim keeps only the listed API per plugin.
# Current Zayn Play must honor apiNames when expanding/remembering APIs
# (standard SitePlugin parsing alone does not suppress an internal API).
CUSTOM_API_NAMES = {
    ("redowan", "9kMovies"): ["9kMovies Info"],
    ("desi", "StreamHubOne"): ["StreamHub One"],
    ("phisher", "StreamPlay"): ["StreamPlay"],
}
DESCRIPTION_OVERRIDES = {
    ("redowan", "9kMovies"): "9kMovies Info - Bollywood, Dual Audio & South Indian Movies",
}

# Never include these, even if a source repo lists them or PICKS is edited:
# UHDmoviesProvider was
# explicitly removed by Samim and must never be re-added by the daily
# auto-sync. IStreamFlare was likewise explicitly removed by Samim.
# Cinefreak was removed by Samim on 2026-12-18 and must never be re-added.
# VegaMoviesProvider (VegaMovies + Rogmovies), CineDozeProvider and
# Rtally were permanently removed by Samim and must never be re-added.
# StreamPlay and MovieLinkBDProvider were explicitly restored by Samim
# on 2026-12-21 and are picks above. Desi vegamovies was explicitly
# picked by Samim; it is not VegaMoviesProvider and stays allowed.
EXCLUDED = {
    "UHDmoviesProvider", "IStreamFlare", "Cinefreak",
    "VegaMoviesProvider", "CineDozeProvider", "Rtally"}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "zayn-play-repo-sync/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def resolve_head(repo, branch):
    """HEAD commit SHA of repo@branch, or None if the API is unreachable.

    Uses GH_TOKEN/GITHUB_TOKEN when present (the sync workflow passes
    the Actions token) so the daily run is not rate-limited.
    """
    url = f"https://api.github.com/repos/{repo}/branches/{branch}"
    headers = {
        "User-Agent": "zayn-play-repo-sync/1.0",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)["commit"]["sha"]
    except Exception as e:  # network / rate limit: fall back to branch URLs
        print(f"WARNING: could not resolve {repo}@{branch} HEAD ({e}); "
              "falling back to branch URLs for this source", file=sys.stderr)
        return None


def pin_url(url, repo, branch, sha):
    """Rewrite a raw branch URL for repo to the pinned commit URL."""
    if not sha or not url:
        return url
    pattern = re.compile(
        r"^(https://raw\.githubusercontent\.com/"
        + re.escape(repo)
        + r")/(?:refs/heads/)?"
        + re.escape(branch)
        + r"/"
    )
    return pattern.sub(r"\1/" + sha + "/", url, count=1)


def update_manifest_plugin_lists(plugins_bytes):
    """Point both manifests at a content-addressed raw plugins.json URL.

    Branch mirrors (jsDelivr @main) can keep serving the previous
    plugins.json for hours after a provider is removed, and purge can
    be throttled. The ?v=<content hash> query makes every changed list
    a brand-new URL on raw GitHub, so no cache anywhere can answer a
    manifest-following app with the old list. Unchanged content keeps
    the same URL, so repeat syncs stay byte-identical.
    """
    digest = hashlib.sha256(plugins_bytes).hexdigest()[:12]
    url = ("https://raw.githubusercontent.com/TheSMandal/zayn-play-repo"
           f"/main/plugins.json?v={digest}")
    for name in ("repo.json", "zaynplay.json"):
        with open(name, encoding="utf-8") as f:
            manifest = json.load(f)
        manifest["pluginLists"] = [url]
        with open(name, "w", encoding="utf-8") as f:
            f.write(json.dumps(manifest, ensure_ascii=False,
                               separators=(",", ":")))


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
    pins = {}
    for key, (repo, branch) in SOURCES.items():
        sha = resolve_head(repo, branch)
        pins[key] = (repo, branch, sha)
        ref = sha or branch
        data = fetch(f"https://raw.githubusercontent.com/{repo}/{ref}/plugins.json")
        plugs = data if isinstance(data, list) else data.get("plugins", [])
        by_source[key] = {p.get("internalName"): p for p in plugs}

    selected = []
    missing = []
    for pick_index, (source, name) in enumerate(PICKS):
        if name in EXCLUDED:
            print(f"ERROR: excluded plugin in PICKS: {name}", file=sys.stderr)
            sys.exit(1)
        entry = by_source[source].get(name)
        if entry is None:
            missing.append(f"{source}:{name}")
            continue
        entry = dict(entry)
        # Pin the .cs3 URL to the same upstream commit the manifest was
        # read from (see SOURCES note: jsDelivr branch-cache staleness).
        repo, branch, sha = pins[source]
        entry["url"] = pin_url(entry.get("url"), repo, branch, sha)
        # Alias first so custom-icon lookup uses the final internalName.
        entry.update(ALIASES.get((source, name), {}))
        api_names = CUSTOM_API_NAMES.get((source, name))
        if api_names is not None:
            entry["apiNames"] = api_names
        description = DESCRIPTION_OVERRIDES.get((source, name))
        if description is not None:
            entry["description"] = description
        # Approved custom icon always overrides the upstream iconUrl.
        icon_key = entry.get("internalName")
        if icon_key in CUSTOM_ICONS:
            entry["iconUrl"] = CUSTOM_ICONS[icon_key]
        entry["_source"] = source  # provenance marker, stripped before write
        entry["_pick"] = pick_index
        selected.append(entry)

    if missing:
        print("ERROR: picks missing from sources:", missing, file=sys.stderr)
        sys.exit(1)
    internals = [p["internalName"] for p in selected]
    if len(set(internals)) != len(internals):
        print("ERROR: duplicate internalName in selected:", internals,
              file=sys.stderr)
        sys.exit(1)

    # Keep exactly the pick order so diffs stay readable.
    selected.sort(key=lambda p: p["_pick"])

    for p in selected:
        p.pop("_source", None)
        p.pop("_pick", None)
        if p.get("internalName") in EXCLUDED:
            print(f"ERROR: excluded plugin selected: {p['internalName']}", file=sys.stderr)
            sys.exit(1)

    plugins_bytes = (json.dumps(selected, ensure_ascii=False, indent=2)
                     + "\n").encode("utf-8")
    with open("plugins.json", "wb") as f:
        f.write(plugins_bytes)
    update_manifest_plugin_lists(plugins_bytes)

    for (source, name), p in zip(PICKS, selected):
        ver = p.get("version")
        prev = old.get(name)
        flag = "" if prev == ver else f"  (was v{prev})" if prev is not None else "  (new)"
        print(f"{source}:{name} v{ver}{flag}")
    print(f"OK: {len(selected)} plugins written to plugins.json")


if __name__ == "__main__":
    main()
