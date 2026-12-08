# Arkitekturo

*Lire l'architecture avec Viollet-le-Duc.* A free, offline Android app ([source](https://github.com/kotchwane/Arkitekturo)) for reading Eugène
Viollet-le-Duc's *Dictionnaire raisonné de l'architecture française du XIe au XVIe siècle*
(1854–1868), with all its drawings.

## Status (0.1, in progress)

- All 497 articles, from the proofread fr.wikisource transcription; footnotes, links between
  articles, figure numbers (96 %), accent-insensitive full-text search.
- All 3,204 drawings, as lossless 8-grey WebP (102 MB; APK 129 MB).
- A church in 3D, after Viollet-le-Duc's ideal cathedral, outside and inside: its parts open the articles.

## Layout

| Path | What |
|---|---|
| `app/` | the Android app (Kotlin, Jetpack Compose, no third-party library) |
| `pipeline/` | Wikisource wikitext → block model → SQLite + WebP drawings (`make data`) |
| `church/` | the church in 3D (one HTML page with three.js), built into the app's assets |
| `tools/` | download and extraction scripts (dump filter, figure download), the icon generator |
| `data/raw/`, `build/` | downloaded and generated data (not in git) |

## Building

```sh
make venv            # once: Python environment (mwparserfromhell, Pillow)
make dump            # once: extract Viollet-le-Duc's pages from the fr.wikisource dump
make figures         # download the drawings (slow, resumable)
make data            # database + drawings into app/src/main/assets
./gradlew :app:assembleDebug
```

## Sources and licences

- Code: GNU General Public License v3 (`LICENSE`).
- Text: Viollet-le-Duc (public domain); transcription by fr.wikisource contributors (CC BY-SA 4.0).
- Drawings: Wikimedia Commons (public domain).
- Font: EB Garamond (SIL Open Font License, `licenses/OFL-EBGaramond.txt`).
- three.js r147 (MIT, `licenses/MIT-three.js.txt`), in `vendor/three-r147`, for the generic church in 3D (`church/`).
