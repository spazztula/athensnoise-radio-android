# Building ATHENSNOISE Radio Android 0.1.4

The 13 December 2026 APK was compiled with OpenJDK and a project-specific DEX converter and APK packager. This directory supplies those tools for use alongside the matching application source in the ATHENSNOISE Radio repository. Extract the export at the repository root so that `tools/release-0.1.4/` and `app/` belong to the same checkout.

| Release identity | Value |
| --- | --- |
| Android package | `rocks.athensnoise.radio.personal` |
| Version name / code | `0.1.4` / `5` |
| Minimum / target Android API | `26` / `34` |
| Original signed APK, SHA-256 | `34bddd8b3fdf15df9e60abd0f6ca80b2eec377ada55d12aaed22a0f45407e516` |
| Original signer certificate, SHA-256 | `a5170e309bb32258d3ae30414ba1063a9b30ad0e7214d05d29ad6c99113e7e28` |
| Original application source ZIP, SHA-256 | `b8095ec99e7100fb1486077556c4cb172c80e10da01049d250db7096c2505167` |

## Build on Linux

Use the 0.1.4 checkout or the `android-project/` directory from the matching application source ZIP. It provides the native Java sources, manifest, station drawable, player HTML and Cliamp notice under `app/src/main/`. If you want to compare the resulting payload against the December release, use that release’s artwork and assets as well as its Java source.

Install the JDK, Python with venv support, GNU patch and the OpenSSL command-line tool. The version table below records the release environment. From the repository root, create a Python environment and run:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install 'cryptography==50.0.0'

python tools/release-0.1.4/build.py \
  --keystore /absolute/path/to/your-radio-signing.p12
```

Supply an RSA PKCS#12 keystore with its matching certificate. The packager reads the password at the terminal. The result is `build/release-0.1.4/ATHENSNOISE-Radio-0.1.4.apk`. Use `--output FILE` for another destination. The driver requires a new output filename and writes it only after signing succeeds.

For an independent build you can create your own keystore outside the checkout. For example, run the following in a private directory where the new file should live:

```sh
keytool -genkeypair -storetype PKCS12 -keyalg RSA -keysize 3072 \
  -validity 3650 -alias radio-local -keystore ./radio-local.p12
```

A build signed with your own key has a different APK fingerprint and cannot update an installation signed by ATHENSNOISE. If you hold the original key, add the following argument to the build command to require the original certificate:

```sh
--expect-cert-sha256 a5170e309bb32258d3ae30414ba1063a9b30ad0e7214d05d29ad6c99113e7e28
```

## Toolchain versions

| Component | Version measured in the retained build environment | Role |
| --- | --- | --- |
| Debian GNU/Linux | 13.7 (trixie), x86-64 | Build host |
| OpenJDK `java`, `javac` and internal ASM | 21.0.13.1, Debian build `21.0.13.1+2-1-deb13u1-Debian` | Compiler and class reader. The app and API declarations target Java 8 bytecode. ASM comes from this JDK. |
| CPython | 3.12.16 | DEX generation, resource compilation, ZIP assembly and signing driver |
| Python `cryptography` | 50.0.0, using OpenSSL 4.0.1 | PKCS#12, JAR signature and APK Signature Scheme v2 |
| zlib | 1.3.2 at build time and runtime | ZIP compression and DEX checksum |
| OpenSSL CLI | 3.5.10 | Independent RSA verification in the package checker |
| JDK `jarsigner` | Same OpenJDK 21.0.13.1 distribution | v1 JAR verification |
| GNU patch | 2.8 in the export environment | Applies the public signing-input change in the new driver |

The app’s separate Gradle configuration declares Android Gradle Plugin 8.7.3 and `compileSdk 35`. Its source README describes Gradle 8.9 with JDK 17. The archived APK build ran without Gradle, an Android SDK, D8/R8, AAPT/AAPT2 or `apksigner`.

## Where each input comes from

| Files in this directory | Provenance and role |
| --- | --- |
| `tools/Dump.java`, `tools/dex.py`, `tools/package.py` | Byte-for-byte copies of the final 0.1.4 class reader, DEX writer and APK packager. The original packager contains its historical keystore path and public certificate fingerprint. |
| `api/android/**/*.java` | The 36 Android framework declaration files used as the compiler classpath. Android provides the framework on the device. Only application classes go through the DEX converter. |
| `BuildConfig.java` | Exact copy of the input generated from the 0.1.4 build configuration. It records release mode, application ID, version name and code. |
| `tools/check_code.py`, `tools/check_package.py` | Original release checks for code, manifest, resources and v2 signature. |
| `build.py`, `portable-signing.patch` | Added for this export. The driver consolidates the release commands. The patch changes only how a staged copy of the packager obtains the caller’s signing key and checks its identity. |
| `payload.sha256`, `check_payload.py` | Reference hashes taken from the released APK and a read-only comparison tool added for this export. |

The build proceeds in this order:

1. Compile the 36 framework declarations to a private intermediate class directory. Compile `app/src/main/java/**/*.java` and `BuildConfig.java` against those declarations with `javac -source 8 -target 8 -Xlint:-options`.
2. Compile `Dump.java` using the JDK’s internal ASM packages. Run it on the application class files in sorted path order to produce `ir.json`. The four `--add-exports` flags for compilation and execution are in `build.py`.
3. Run `dex.py` to translate the intermediate representation to `classes.dex` (DEX 035). The converter implements the bytecode operations used by this release.
4. Run `package.py` to compile the binary manifest and single-drawable resource table, align and store the resource table, and package the icon, DEX and complete assets tree. This includes `assets/LICENSES/cliamp-MIT.txt`. The packager signs the JAR entries (v1), then the APK (v2, RSA PKCS#1 v1.5 with SHA-256).

## Verify an APK

With the Python environment active, point `apk` to the file you want to check. The commands read the APK in place.

```sh
tools=tools/release-0.1.4
apk=build/release-0.1.4/ATHENSNOISE-Radio-0.1.4.apk

java -m jdk.jartool/sun.security.tools.jarsigner.Main -verify "$apk"
python -E "$tools/tools/check_package.py" "$apk"
python -E "$tools/tools/check_code.py" "$apk"
python -E "$tools/check_payload.py" "$apk"
sha256sum "$apk"
```

The first command checks v1. The next two check the v2 signature and content digest, manifest, resource table, icon, DEX and WebView bindings. `check_payload.py` compares the set of six non-signature entries and their uncompressed bytes against the original release, independently of the signing key. An intentional change to the icon or the player HTML will therefore produce a specific payload mismatch. The last command gives the digest of the *entire signed file*.

For this export, all six payload entries, the v1/v2 signatures and the original code checks were verified against the existing release. The application was not recompiled or re-signed, so a fresh end-to-end reproduction has not been tested.

The project-specific build source in this directory accompanies the repository under GPL-3.0-or-later. See the repository’s `LICENSE` and the notices accompanying the application assets.
