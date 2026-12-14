# ATHENSNOISE Radio for Android

**Music without the algorithm.**

An independent Android radio receiver for [ATHENSNOISE.ROCKS](https://www.athensnoise.rocks/), a human-curated underground music platform and internet radio station.

The application grew out of the ATHENSNOISE web and mini players. It combines a bundled HTML/CSS/JavaScript interface with a small native Java layer for Android playback and media controls. The phone is the hardware. ATHENSNOISE is the instrument.

## Features

- Live HTTPS MP3 radio stream, with live track information and artwork.
- 28 skins, spectrum visualisation and a layout adapted to portrait and landscape screens.
- Background playback, native media session and playback notification.
- WebSocket metadata updates with HTTPS polling fallback.
- No account requirement, advertising SDK or dedicated analytics SDK.

## Screenshots

<p align="center">
  <img src="docs/screenshots/athensnoise.jpg" width="210" alt="ATHENSNOISE skin">
  <img src="docs/screenshots/dracula.jpg" width="210" alt="Dracula skin">
  <img src="docs/screenshots/gruvbox.jpg" width="210" alt="Gruvbox skin">
  <img src="docs/screenshots/skin-selector.jpg" width="210" alt="Skin selection drawer">
</p>

28 selectable skins, with live spectrum visualisation,
album artwork and real-time track information.

### Official release build tools

The original 0.1.4 APK was compiled using a project-specific Java-to-DEX and APK packaging workflow.

The original build tools, Android API declarations, verification scripts and toolchain documentation are available in [tools/release-0.1.4/](tools/release-0.1.4/README.md).

Independent developers can supply their own signing key. The official ATHENSNOISE signing key remains private.

End-to-end build reproducibility has not yet been established.

## Installation

Requires Android 8.0 (API 26) or later.

Official signed APKs, when published, will be available from this repository's [Releases](https://github.com/spazztula/athensnoise-radio-android/releases). Download the APK, open it on your handset and allow installation from the selected source if Android requests it. Existing official installations can be updated in place using an APK signed with the same key and a higher version code.

Open the application and tap **Play live**. Use **Skins** to change its appearance. Android and the handset manufacturer control the layout of the native media notification and lock-screen controls.

## Build from source

Requirements:

- JDK 17
- Gradle 8.9 (no Gradle wrapper is currently included)
- Android SDK Platform 35 and the corresponding build tools
- Android Gradle Plugin 8.7.3 (resolved by Gradle)

Configure the Android SDK with `ANDROID_HOME` or a local, untracked `local.properties` file containing `sdk.dir=/path/to/android-sdk`.

```sh
git clone https://github.com/spazztula/athensnoise-radio-android.git
cd athensnoise-radio-android
gradle :app:assembleDebug
```

The debug APK is written to `app/build/outputs/apk/debug/app-debug.apk`. Android's standard debug signing does not require the official release signing key. A debug APK cannot replace an official installation signed with a different key; use a separate test device or emulator.

For an independently signed release, run `gradle :app:assembleRelease` without the maintainer's signing files and sign the resulting unsigned APK with your own key using the Android SDK tools. The original release signing key is private and is not distributed with the source. Never commit signing material or passwords.

Official release binaries have historically been built using a separate local Java-to-DEX and APK packaging workflow. Bit-for-bit reproducibility using Gradle has not yet been established.

## Network and privacy

The player connects to ATHENSNOISE's radio infrastructure for audio and metadata, and loads station artwork and supplied HTTPS cover images. Normal server-side listener statistics apply. The application uses a version-derived User-Agent, such as `Athensnoise-Player4Android/0.1.4`, instead of the default WebView identifier containing handset and Android build details. This is a client identifier, not a unique installation identifier.

## Inspiration & acknowledgements

The skin system and visual direction of ATHENSNOISE Radio draw significant inspiration from [Cliamp](https://github.com/bjarneo/cliamp), the open-source terminal music player created by Bjarne Øverli.

Cliamp's approach to theming, colour palettes and player aesthetics, including examples on its [project site](https://www.cliamp.stream/), helped shape the ATHENSNOISE web, mini and Android players. Several skins incorporate or adapt Cliamp palettes alongside our own designs.

Many thanks to Bjarne and the Cliamp contributors for sharing their work.

- Cliamp: MIT licence, reproduced in [LICENSES/cliamp-MIT.txt](LICENSES/cliamp-MIT.txt) and bundled in the player assets.
- [Barlow](https://github.com/jpt/barlow): SIL Open Font License 1.1; the embedded typeface retains its original licence notice in `app/src/main/assets/player.html`.

## Licence

The original ATHENSNOISE application code is licensed under the **GNU General Public License, version 3 or (at your option) any later version** (`GPL-3.0-or-later`). See [LICENSE](LICENSE).

Third-party material remains subject to its respective licence. The software licence does not grant rights to the ATHENSNOISE trademarks or broadcast music. The origin and licensing of the station illustration are documented in the Station artwork section below.

## Project links

- [ATHENSNOISE.ROCKS](https://www.athensnoise.rocks/)
- [Web radio player](https://www.athensnoise.rocks/player/)
- [CrustyDev.com](https://www.crustydev.com/)
- [Changelog](CHANGELOG.md)

### Station artwork

The Android launcher icon (`station.png`) and the fallback cover
in `player.html` derive from an AI-generated loudspeaker illustration
created for ATHENSNOISE in December 2026.

ATHENSNOISE adapted the artwork for the player. To the extent
ATHENSNOISE holds copyright in these assets, it licenses them
under GPL-3.0-or-later.
