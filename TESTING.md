# Tests

## Unit tests (no device)

```sh
./gradlew testDebugUnitTest
```

`app/src/test`: the search snippets (`SnippetTest`).

## UI tests (on the emulator)

```sh
ANDROID_SERIAL=emulator-5554 ./gradlew connectedDebugAndroidTest
```

`app/src/androidTest`: the app itself, driven on the emulator.

- **Always set `ANDROID_SERIAL` to the emulator.** Without it, Gradle runs the tests on every connected device,
  a phone plugged in included. `adb devices` gives the emulator's name.
- The run installs the debug app, then uninstalls it: its settings (theme, language) are lost.
- The results: `app/build/reports/androidTests/connected/debug/index.html`.

| Test | What it guards |
|---|---|
| `SearchStaysTest` | In Articles, a letter chosen, then the search field tapped (and a wait, the keyboard opening), then a search typed: the list must not slide back up to the title. This bug came back four times (2026-12-11, 12-12, 12-17 twice), each after a change to the home screen. |
| `LocalizationTest` | English and Russian choices show their translation coverage; localized article search opens a short presentation with the original-source link, and Abacus also links its ready English Wikisource translation. |

**Run the UI tests after every change to the home screen** (`IndexScreen.kt`: the list, the bar, the tabs, the
search field, the title) and before every release.
