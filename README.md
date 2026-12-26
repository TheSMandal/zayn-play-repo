# ZAYNPLAY PREMIUM

<img src="icons/samim.jpg" alt="Samim Mandal" width="96" height="96">

**Samim Mandal**

Samim's own curated CloudStream repo — only the providers he picked.

## What's inside

35 plugins from 6 source repos, in this order:

CastleTvProvider, MovieBoxProviderIN, SonyLIVProvider, CNC Verse (Netflix,
Prime Video, Hotstar, Disney, Marvel, Star Wars, Pixar), MovieBoxProvider,
MicroTV, HindiDrama, ZDKSerials, WatchDrama, AllMovieLandProvider, FourKHDHub
(4K HDHUB), HDhub4u, Movies4u, Hdmovie2, MLSBDProvider, BanglaPlex,
MoviesDrive, MultiMoviesProvider, DudeFilms, AniVortex, MovieNestBD,
StreamPlay, MovieLinkBDProvider, 9kMovies, CineDoze, JustPlay, Play4u,
DesireMovies, FilmyFly, India4Movies, Joya9Tv, MoviesDrive Hindi,
StreamHub One, TheMoviesFlix, VegaMovies.

**CNC Repo (7):** CastleTvProvider, MovieBoxProviderIN, SonyLIVProvider,
CNC Verse, MovieBoxProvider, MLSBDProvider, MovieLinkBDProvider.

**Phisher Repo (13):** AllMovieLandProvider, FourKHDHub, HDhub4u, Movies4u,
Hdmovie2, BanglaPlex, MoviesDrive, MultiMoviesProvider, DudeFilms, AniVortex,
MovieNestBD, StreamPlay, ZDKSerials.

**Redowan Repo (2):** 9kMovies, CineDoze.

**Raghav Repo (2):** JustPlay, Play4u.

**AllForU Repo (2):** HindiDrama, MicroTV.

**Desi Repo (9):** DesireMovies, FilmyFly, India4Movies, Joya9Tv,
MoviesDrive Hindi, StreamHub One, TheMoviesFlix, VegaMovies, WatchDrama.

## Add it to the app

Add this URL as a repository in Zayn Play (Settings → Providers → Add Repository):

```
https://raw.githubusercontent.com/TheSMandal/zayn-play-repo/main/repo.json
```

## How auto-update works

The plugin files themselves stay hosted in the original repos — this repo only
lists them. A scheduled job (`.github/workflows/sync-manifest.yml`, hourly,
plus manual run) re-reads the CNC + Phisher + Redowan + Raghav +
AllForU + Desi plugin lists and rebuilds `plugins.json` with the latest
version, download link and hash of each picked plugin, preserving Samim's
order and custom icons. If one source fails, its previous entries are kept,
the other sources still update, and the run is marked failed so the
problem is visible. When a source repo updates a plugin, the new version
appears here automatically, and the app offers the update like any normal
repo update. Nothing to do by hand.

To add or remove a picked plugin, edit the `PICKS` list in `scripts/sync.py`.
