<p align="center">
  <img src="fastlane/metadata/android/en-US/images/icon.png" width="120" alt="">
</p>

# Arkitekturo

*Lire l'architecture avec Viollet-le-Duc.*

A free, offline Android app for exploring and understanding medieval architecture, above all Romanesque and Gothic
churches, with the architect who studied and restored so many of them: Eugène Viollet-le-Duc, and his *Dictionnaire raisonné de l'architecture
française du XIe au XVIe siècle* (1854–1868). In front of a portal, a vault or a capital, find what it is called, how
it was built, when, and where else to see it, in his words and his drawings.

The interface is in French, Esperanto, English and Russian. All articles are complete in French and Esperanto;
English and Russian show translated titles and short descriptions with links to the French originals. Ten articles
also link to ready English translations on Wikisource.

<p align="center">
  <img src="fastlane/metadata/android/en-US/images/phoneScreenshots/1.png" width="160" alt="Où regarder: his ideal cathedral, its parts to touch">
  <img src="fastlane/metadata/android/en-US/images/phoneScreenshots/2.png" width="160" alt="A drawing with names to touch">
  <img src="fastlane/metadata/android/en-US/images/phoneScreenshots/3.png" width="160" alt="The page of a place: Vézelay">
  <img src="fastlane/metadata/android/en-US/images/phoneScreenshots/4.png" width="160" alt="An article and its drawing">
  <img src="fastlane/metadata/android/en-US/images/phoneScreenshots/5.png" width="160" alt="Inside the church in 3D">
</p>

<p align="center">
  <a href="https://f-droid.org/packages/io.github.kotchwane.arkitekturo/"><img src="https://fdroid.gitlab.io/artwork/badge/get-it-on.png" height="80" alt="Get it on F-Droid"></a>
</p>
<p align="center">Or download the APK from the <a href="https://github.com/kotchwane/Arkitekturo/releases/latest">GitHub releases</a>.</p>

## What it does

- **Où regarder** — explore a church by its parts. Touch a portal, a rose window or a flying buttress on his ideal
  cathedral, or a name on one of his drawn churches, and read what he says about it, with his drawings of it.
- **Lieux** — the churches and towns he writes about (875 places, about 12,000 passages and 2,100 drawings). Each
  place has its own page: his drawings of it first, grouped by part of the church in the order of a visit, each
  with the sentence that calls it, then everything he says about it. "Autour de moi" sorts the places by
  distance.
- **Articles** — the whole *Dictionnaire*: its 497 articles and 3,207 drawings, with the links between articles,
  full-text search, and the letters engraved on the drawings (A, B, b′…) linked both ways with the text that
  explains them.
- **Four languages** — the app and all 497 articles translated into Esperanto, to choose in Réglages (settings); a long
  press on a sentence shows the original. English and Russian have complete interfaces and short descriptions of all
  497 articles, with original-source links instead of unreviewed translations of long texts. His Latin and Old French
  quotations are translated, in French as in Esperanto.
- **En 3D** — a church after his ideal cathedral, to turn around and walk into: touching one of its parts opens
  its article.

No account, no ads, no tracking, no Internet access: everything is in the app. Location is asked only when you
tap "Autour de moi", and it never leaves the phone.

## Layout

| Path | What |
|---|---|
| `app/` | the Android app (Kotlin, Jetpack Compose); its assets hold the database and the drawings |
| `pipeline/` | Wikisource wikitext → block model → SQLite + WebP drawings (`make data`), and the hand-made tables (parts of the church, names on the drawings, places) |
| `church/` | the church in 3D (one HTML page with three.js), built into the app's assets |
| `tools/` | download and extraction scripts (dump filter, drawings, Wikidata), the icon generator |
| `data/raw/`, `drawings/`, `build/` | downloaded and intermediate data (not in git) |

## Building

The database and the drawings are in git, so the app builds right away:

```sh
./gradlew :app:assembleDebug
```

To rebuild them from the sources:

```sh
make venv            # once: Python environment (mwparserfromhell, Pillow)
make dump            # once: extract Viollet-le-Duc's pages from the fr.wikisource dump
make figures         # download the drawings (slow, resumable)
make data            # database + drawings into app/src/main/assets
```

## Sources and licences

- Code: GNU General Public License v3 (`LICENSE`).
- Text: Viollet-le-Duc (public domain); transcription by the fr.wikisource contributors, under
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The database built from it
  (`app/src/main/assets/dictionnaire.db`) is under the same licence.
- Drawings: the *Dictionnaire*'s engravings, from Wikimedia Commons (public domain); the figure numbers, engravers'
  signatures and notes added to some copies are painted out. The two braces of the colour table in *Vitrail* are
  by Vieux têtard on Wikimedia Commons, under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
- Places: the "Index communes" of the *Dictionnaire* on Wikisource (CC BY-SA 4.0); coordinates and dedications
  from Wikidata (CC0).
- English terminology and ten short descriptions: the collaborative
  [English Wikisource translation](https://en.wikisource.org/wiki/Translation:Dictionary_of_French_Architecture_from_the_11th_to_16th_Century)
  (CC BY-SA 4.0). Other English and Russian article descriptions are short editorial summaries linked to the French originals.
- Font: EB Garamond (SIL Open Font License, `licenses/OFL-EBGaramond.txt`).
- three.js r147 (MIT, `licenses/MIT-three.js.txt`), in `vendor/three-r147`, for the church in 3D.
