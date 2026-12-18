# ZAYNPLAY PREMIUM

<img src="icons/samim.jpg" alt="Samim Mandal" width="96" height="96">

**Samim Mandal**

Samim's own curated CloudStream repo — only the providers he picked.

## What's inside

16 plugins from 2 source repos:

**CNC Repo (7):** CastleTvProvider, SonyLIVProvider, CNC Verse (Netflix, Prime Video, Hotstar,
Disney, Marvel, Star Wars, Pixar), MovieBoxProviderIN, MLSBDProvider,
MovieLinkBDProvider, VegaMoviesProvider (VegaMovies + Rogmovies).

**Phisher Repo (9):** AllMovieLandProvider, BanglaPlex, DudeFilms,
FourKHDHub (4K HDHUB), HDhub4u, Movies4u,
MoviesDrive, MultiMoviesProvider, StreamPlay.

## Add it to the app

Add this URL as a repository in Zayn Play (Settings → Providers → Add Repository):

```
https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/repo.json
```

## How auto-update works

The plugin files themselves stay hosted in the original repos — this repo only
lists them. A scheduled job (`.github/workflows/sync-manifest.yml`, daily at
03:00 UTC, plus manual run) re-reads the CNC + Phisher plugin lists and
rebuilds `plugins.json` with the latest version, download link and hash of
each picked plugin. When a source repo updates a plugin, the new version
appears here automatically, and the app offers the update like any normal
repo update. Nothing to do by hand.

To add or remove a picked plugin, edit the `PICKS` list in `scripts/sync.py`.
