# ZAYNPLAY PREMIUM

<img src="icons/samim.jpg" alt="Samim Mandal" width="96" height="96">

**Samim Mandal**

Samim's own curated CloudStream repo — only the providers he picked.

## What's inside

22 plugins from 3 source repos, in this order:

CastleTvProvider, MovieBoxProviderIN, SonyLIVProvider, CNC Verse (Netflix,
Prime Video, Hotstar, Disney, Marvel, Star Wars, Pixar), MovieBoxProvider,
AllMovieLandProvider, FourKHDHub (4K HDHUB), HDhub4u, Movies4u, Hdmovie2,
MLSBDProvider, BanglaPlex, MoviesDrive,
MultiMoviesProvider, DudeFilms, AniVortex, MovieNestBD, StreamPlay,
ZDKSerials, MovieLinkBDProvider, 9kMovies, CineDoze.

**CNC Repo (7):** CastleTvProvider, MovieBoxProviderIN, SonyLIVProvider,
CNC Verse, MovieBoxProvider, MLSBDProvider, MovieLinkBDProvider.

**Phisher Repo (9):** AllMovieLandProvider, FourKHDHub, HDhub4u, Movies4u,
Hdmovie2, BanglaPlex, MoviesDrive, MultiMoviesProvider, DudeFilms, AniVortex, MovieNestBD, StreamPlay,
ZDKSerials, MovieLinkBDProvider, 9kMovies, CineDoze.

## Add it to the app

Add this URL as a repository in Zayn Play (Settings → Providers → Add Repository):

```
https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/repo.json
```

## How auto-update works

The plugin files themselves stay hosted in the original repos — this repo only
lists them. A scheduled job (`.github/workflows/sync-manifest.yml`, daily at
03:00 UTC, plus manual run) re-reads the CNC + Phisher + Redowan plugin lists and
rebuilds `plugins.json` with the latest version, download link and hash of
each picked plugin. When a source repo updates a plugin, the new version
appears here automatically, and the app offers the update like any normal
repo update. Nothing to do by hand.

To add or remove a picked plugin, edit the `PICKS` list in `scripts/sync.py`.
