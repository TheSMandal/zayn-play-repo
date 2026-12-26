#!/usr/bin/env python3
"""Sync Samim's curated plugin list from the six source repos.

Reads the CNC, Phisher, Redowan, Raghav, AllForU and Desi plugins.json files,
picks ONLY Samim's 34 chosen
plugins, and rewrites plugins.json with the LATEST version, URL, fileHash
and fileSize from the sources. Custom iconUrls (CUSTOM_ICONS, hosted in
this repo's icons/ folder), the pick order below, and the
UHDmoviesProvider, IStreamFlare, Cinefreak, VegaMoviesProvider,
CineDozeProvider, Rtally and Play4u exclusions are preserved on every sync.

Failure behaviour (2026-12-27): every source is fetched fresh each run
(HEAD resolved via the GitHub API, manifest + .cs3 pinned to that commit).
If ONE source fails (HEAD unresolvable, manifest fetch error, a pick
missing upstream, or a .cs3 URL that cannot be commit-pinned), that
source's previous entries are preserved exactly and the other five
sources still update. The failure is never silent: it is printed as a
GitHub Actions ::error:: annotation, listed in the per-source summary
(log + step summary), exported as sync_failed=true, and the workflow
fails the job AFTER committing the partial update. Nothing is written
at all only when a pick has no previous entry to preserve, or on a
duplicate/excluded internalName.

Each pick is (source, internalName): the source matters because the same
internalName can exist in BOTH repos with different versions.
Only the designated source's entry is ever taken.

Run by .github/workflows/sync-manifest.yml every hour + on demand.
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
import time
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
# hourly sync can never revert them to the low-quality source icons.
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
# Denylist twin of CUSTOM_API_NAMES: the removed inners by name, so
# suppression also holds on name-only paths and even if a whitelist
# read fails open. Samim removed these three; they must not return.
CUSTOM_HIDDEN_API_NAMES = {
    ("redowan", "9kMovies"): ["9kMovies Org"],
    ("desi", "StreamHubOne"): ["Cwunchyroll"],
    ("phisher", "StreamPlay"): ["StreamPlay-Anime"],
}
DESCRIPTION_OVERRIDES = {
    ("redowan", "9kMovies"): "9kMovies Info - Bollywood, Dual Audio & South Indian Movies",
}

# Never include these, even if a source repo lists them or PICKS is edited:
# UHDmoviesProvider was
# explicitly removed by Samim and must never be re-added by the hourly
# auto-sync. IStreamFlare was likewise explicitly removed by Samim.
# Cinefreak was removed by Samim on 2026-12-18 and must never be re-added.
# VegaMoviesProvider (VegaMovies + Rogmovies), CineDozeProvider and
# Rtally were permanently removed by Samim and must never be re-added.
# StreamPlay and MovieLinkBDProvider were explicitly restored by Samim
# on 2026-12-21 and are picks above. Desi vegamovies was explicitly
# picked by Samim; it is not VegaMoviesProvider and stays allowed.
# Play4u was permanently removed by Samim on 2026-12-21 and must
# never be re-added by the hourly auto-sync.
EXCLUDED = {
    "UHDmoviesProvider", "IStreamFlare", "Cinefreak",
    "VegaMoviesProvider", "CineDozeProvider", "Rtally", "Play4u"}


class SourceError(Exception):
    """One upstream source failed; its previous entries are preserved."""


def _get_json(url, headers=None, attempts=3):
    """GET JSON with a few retries so a transient blip is not a failure."""
    last = None
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "zayn-play-repo-sync/1.0",
                              **(headers or {})})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # network / HTTP / bad JSON: retry, then raise
            last = e
            if attempt < attempts:
                print(f"WARNING: GET {url} failed ({e}); "
                      f"retry {attempt + 1}/{attempts}", file=sys.stderr)
                time.sleep(5 * attempt)
    raise SourceError(f"GET {url} failed after {attempts} attempts: {last}")


def fetch(url):
    return _get_json(url)


def resolve_head(repo, branch):
    """HEAD commit SHA of repo@branch; raises SourceError on failure.

    Uses GH_TOKEN/GITHUB_TOKEN when present (the sync workflow passes
    the Actions token) so the hourly run is not rate-limited. There is
    deliberately NO branch-URL fallback: shipping unpinned branch URLs
    can serve a stale cached .cs3 against a new manifest, so a source
    whose HEAD cannot be resolved keeps its previous pinned entries
    for this run and the failure is reported (see module docstring).
    """
    url = f"https://api.github.com/repos/{repo}/branches/{branch}"
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    sha = _get_json(url, headers=headers)["commit"]["sha"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha or ""):
        raise SourceError(f"{repo}@{branch} HEAD is not a commit SHA: {sha!r}")
    return sha


def pin_url(url, repo, branch, sha):
    """Rewrite a branch URL for repo to the pinned commit URL.

    Handles the raw, jsDelivr and github.com/raw branch forms, and an
    already-pinned URL for the same commit. Returns None when the URL
    cannot be pinned, so the caller preserves the previous entry and
    reports it instead of silently shipping a cacheable branch URL.
    """
    if not sha or not url:
        return None
    if url.startswith(f"https://raw.githubusercontent.com/{repo}/{sha}/"):
        return url
    patterns = [
        r"^https://raw\.githubusercontent\.com/" + re.escape(repo)
        + r"/(?:refs/heads/)?" + re.escape(branch) + r"/",
        r"^https://cdn\.jsdelivr\.net/gh/" + re.escape(repo)
        + r"@(?:refs/heads/)?" + re.escape(branch) + r"/",
        r"^https://github\.com/" + re.escape(repo)
        + r"/raw/(?:refs/heads/)?" + re.escape(branch) + r"/",
    ]
    for pattern in patterns:
        pinned, n = re.subn(
            pattern,
            f"https://raw.githubusercontent.com/{repo}/{sha}/",
            url, count=1)
        if n:
            return pinned
    return None


def final_internal_name(source, name):
    return ALIASES.get((source, name), {}).get("internalName", name)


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
    # Previous entries, keyed by final internalName, so a failed source
    # or pick can be preserved exactly (order/icon/apiNames/pinned URL).
    old_entries = {}
    try:
        with open("plugins.json", encoding="utf-8") as f:
            for p in json.load(f):
                old_entries[p["internalName"]] = p
    except FileNotFoundError:
        pass

    failures = []  # human-readable, one per failed source/pick

    def report_failure(message):
        failures.append(message)
        # ::error:: is a GitHub Actions annotation: visible on the run
        # page, not just buried in the log.
        print(f"::error::{message}", file=sys.stderr)
        print(f"ERROR: {message}", file=sys.stderr)

    # Fetch every source fresh, independently: one source failing must
    # not block the other five.
    by_source = {}
    pins = {}
    source_status = {}
    for key, (repo, branch) in SOURCES.items():
        try:
            sha = resolve_head(repo, branch)
            data = fetch(
                f"https://raw.githubusercontent.com/{repo}/{sha}/plugins.json")
            plugs = data if isinstance(data, list) else data.get("plugins", [])
            if not plugs:
                raise SourceError(f"{repo}@{sha[:12]} plugins.json is empty")
            by_source[key] = {p.get("internalName"): p for p in plugs}
            pins[key] = (repo, branch, sha)
            source_status[key] = f"OK {repo}@{branch} {sha[:12]}"
        except Exception as e:
            by_source[key] = None
            pins[key] = (repo, branch, None)
            source_status[key] = f"FAILED {repo}@{branch}: {e}"
            report_failure(
                f"source {key} ({repo}@{branch}) failed, previous entries "
                f"preserved, other sources still sync: {e}")

    selected = []
    hard_errors = []
    for pick_index, (source, name) in enumerate(PICKS):
        if name in EXCLUDED:
            hard_errors.append(f"excluded plugin in PICKS: {name}")
            continue
        final_name = final_internal_name(source, name)
        entry = None
        problem = None
        if by_source[source] is None:
            problem = f"source {source} unavailable"
        else:
            upstream = by_source[source].get(name)
            if upstream is None:
                problem = f"{source}:{name} missing from upstream manifest"
            elif upstream.get("version") is None or not upstream.get("url"):
                problem = f"{source}:{name} upstream entry lacks version/url"
            else:
                entry = dict(upstream)
                # Pin the .cs3 URL to the same upstream commit the
                # manifest was read from (branch-cache staleness).
                repo, branch, sha = pins[source]
                pinned = pin_url(entry.get("url"), repo, branch, sha)
                if pinned is None:
                    problem = (f"{source}:{name} .cs3 URL cannot be "
                               f"commit-pinned: {entry.get('url')}")
                    entry = None
                else:
                    entry["url"] = pinned
        if entry is None:
            # Preserve the previous entry exactly; never drop a pick
            # and never block the other sources for this one.
            if final_name in old_entries:
                entry = dict(old_entries[final_name])
                if by_source[source] is not None:
                    report_failure(
                        f"{problem}; previous {final_name} "
                        f"v{entry.get('version')} preserved")
            else:
                hard_errors.append(
                    f"{problem}; no previous {final_name} entry to preserve")
                continue
        else:
            # Alias first so custom-icon lookup uses the final internalName.
            entry.update(ALIASES.get((source, name), {}))
            api_names = CUSTOM_API_NAMES.get((source, name))
            if api_names is not None:
                entry["apiNames"] = api_names
            hidden_api_names = CUSTOM_HIDDEN_API_NAMES.get((source, name))
            if hidden_api_names is not None:
                entry["hiddenApiNames"] = hidden_api_names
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

    if hard_errors:
        for message in hard_errors:
            print(f"::error::{message}", file=sys.stderr)
            print(f"ERROR: {message}", file=sys.stderr)
        print("ERROR: nothing written", file=sys.stderr)
        sys.exit(1)
    internals = [p["internalName"] for p in selected]
    if len(set(internals)) != len(internals):
        print(f"::error::duplicate internalName in selected: {internals}",
              file=sys.stderr)
        sys.exit(1)
    if len(selected) != len(PICKS):
        print(f"::error::selected {len(selected)} != picks {len(PICKS)}",
              file=sys.stderr)
        sys.exit(1)

    # Keep exactly the pick order so diffs stay readable.
    selected.sort(key=lambda p: p["_pick"])

    for p in selected:
        p.pop("_source", None)
        p.pop("_pick", None)
        if p.get("internalName") in EXCLUDED:
            print(f"::error::excluded plugin selected: {p['internalName']}",
                  file=sys.stderr)
            sys.exit(1)

    plugins_bytes = (json.dumps(selected, ensure_ascii=False, indent=2)
                     + "\n").encode("utf-8")
    with open("plugins.json", "wb") as f:
        f.write(plugins_bytes)
    update_manifest_plugin_lists(plugins_bytes)

    for (source, name), p in zip(PICKS, selected):
        ver = p.get("version")
        prev_entry = old_entries.get(final_internal_name(source, name))
        prev = prev_entry.get("version") if prev_entry else None
        flag = "" if prev == ver else f"  (was v{prev})" if prev is not None else "  (new)"
        print(f"{source}:{name} v{ver}{flag}")

    # Per-source summary: always in the log, and in the run's step
    # summary when running under GitHub Actions.
    summary_lines = ["", "Per-source sync summary:"]
    for key in SOURCES:
        picks = [n for s, n in PICKS if s == key]
        summary_lines.append(
            f"- {key}: {source_status[key]} ({len(picks)} picks)")
    if failures:
        summary_lines.append(
            f"RESULT: PARTIAL - {len(failures)} failure(s), previous "
            "entries preserved for those, other sources updated. "
            "The workflow will fail this run after committing.")
    else:
        summary_lines.append(
            f"RESULT: OK - all {len(SOURCES)} sources synced fresh, "
            f"{len(selected)} plugins written to plugins.json")
    print("\n".join(summary_lines))

    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as f:
            f.write("## Zayn Play repo sync\n\n")
            for key in SOURCES:
                picks = [n for s, n in PICKS if s == key]
                f.write(f"- **{key}**: {source_status[key]} "
                        f"({len(picks)} picks)\n")
            for message in failures:
                f.write(f"- FAILED: {message}\n")
            f.write(f"\n{summary_lines[-1]}\n")

    # The workflow commits first, then fails the job when this is true,
    # so a partial sync is both applied and visibly red - never silent.
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a", encoding="utf-8") as f:
            f.write(f"sync_failed={'true' if failures else 'false'}\n")
            failed_sources = ",".join(
                k for k in SOURCES if by_source[k] is None)
            f.write(f"failed_sources={failed_sources}\n")


if __name__ == "__main__":
    main()
