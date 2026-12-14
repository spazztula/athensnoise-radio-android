#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run the retained 0.1.4 release tools in an isolated directory on Linux."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
APK_NAME = "ATHENSNOISE-Radio-0.1.4.apk"
JAVAC = ["java", "-m", "jdk.compiler/com.sun.tools.javac.Main"]
JAVA8 = ["-source", "8", "-target", "8", "-Xlint:-options"]
ASM_EXPORTS = [
    "--add-exports=java.base/jdk.internal.org.objectweb.asm" + suffix + "=ALL-UNNAMED"
    for suffix in ("", ".tree", ".tree.analysis", ".util")
]


def certificate_fingerprint(value):
    value = value.replace(":", "").lower()
    if not re.fullmatch(r"[a-f0-9]{64}", value):
        raise argparse.ArgumentTypeError("expected a SHA-256 certificate fingerprint")
    return value


def check_release_config(project):
    gradle = (project / "app/build.gradle").read_text(encoding="utf-8")
    # These literals are also embedded in the retained 0.1.4 packager / BuildConfig.
    expected = {
        "applicationId": "'rocks.athensnoise.radio.personal'",
        "versionCode": "5",
        "versionName": "'0.1.4'",
        "minSdk": "26",
        "targetSdk": "34",
    }
    for key, value in expected.items():
        if not re.search(rf"^\s*{key}\s+{re.escape(value)}\s*$", gradle, re.MULTILINE):
            raise SystemExit(f"Expected {key} {value} in the 0.1.4 app/build.gradle")


def build(stage, project, signing_args):
    release = stage / "work/apk014"
    tools = release / "tools"
    build_dir = release / "build"
    tools.mkdir(parents=True)
    (release / "project").symlink_to(project, target_is_directory=True)
    for name in ("package.py", "dex.py"):
        shutil.copyfile(HERE / "tools" / name, tools / name)
    subprocess.run(
        ["patch", "--batch", "--forward", "--fuzz=0", tools / "package.py", HERE / "portable-signing.patch"],
        check=True,
    )

    api_classes = build_dir / "api-classes"
    app_classes = build_dir / "classes"
    dumper = build_dir / "dump"
    for directory in (api_classes, app_classes, dumper):
        directory.mkdir(parents=True)
    api_sources = sorted((HERE / "api").rglob("*.java"))
    app_sources = sorted((project / "app/src/main/java").rglob("*.java"))
    subprocess.run([*JAVAC, *JAVA8, "-d", api_classes, *api_sources], check=True)
    subprocess.run(
        [*JAVAC, *JAVA8, "-classpath", api_classes, "-d", app_classes,
         *app_sources, HERE / "BuildConfig.java"],
        check=True,
    )
    subprocess.run([*JAVAC, *ASM_EXPORTS, "-d", dumper, HERE / "tools/Dump.java"], check=True)
    with (build_dir / "ir.json").open("wb") as ir:
        subprocess.run(
            ["java", *ASM_EXPORTS, "-cp", dumper, "Dump", *sorted(app_classes.rglob("*.class"))],
            stdout=ir, check=True,
        )
    # -E keeps inherited PYTHONOPTIMIZE from disabling the historic tools' assertions.
    subprocess.run([sys.executable, "-E", tools / "dex.py"], check=True)
    subprocess.run([sys.executable, "-E", tools / "package.py", *signing_args], check=True)
    return stage / APK_NAME


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=HERE.parents[1],
                        help="repository containing the 0.1.4 app/ directory")
    parser.add_argument("--keystore", type=Path, required=True,
                        help="external RSA PKCS#12 file; password is prompted at the terminal")
    parser.add_argument("--expect-cert-sha256", type=certificate_fingerprint,
                        help="require a specific public signing certificate")
    parser.add_argument("--output", type=Path,
                        help=f"new file to create (default: PROJECT/build/release-0.1.4/{APK_NAME})")
    args = parser.parse_args()
    project = args.project.resolve()
    check_release_config(project)
    keystore = args.keystore.resolve()
    if not keystore.is_file():
        parser.error("--keystore must name an existing PKCS#12 file")
    output = args.output or project / "build/release-0.1.4" / APK_NAME
    output = output.absolute()
    if os.path.lexists(output):
        parser.error(f"output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    signing_args = ["--keystore", keystore]
    if args.expect_cert_sha256:
        signing_args.extend(["--expect-cert-sha256", args.expect_cert_sha256])
    # Staging on the output filesystem lets link() publish atomically without overwriting.
    with tempfile.TemporaryDirectory(prefix=".athensnoise-", dir=output.parent) as tmp:
        apk = build(Path(tmp), project, signing_args)
        os.link(apk, output)
    print(f"Signed APK written to {output}")


if __name__ == "__main__":
    main()
