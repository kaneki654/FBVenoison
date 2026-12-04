"""Package a built FBVenoison folder and write the release manifest.

The Release center checks
https://github.com/kaneki654/FBVenoison/releases/latest/download/manifest.json,
which always points at the newest published release. This tool writes that
manifest (version, the version-specific package URL, its SHA-256, notes) next
to the zipped suite; the "Windows suite build" workflow uploads both to a new
GitHub Release when it is run with "publish" ticked.

    python tools_publish_suite.py release/FBVenoison --out release --notes "..."

Private state never ships: device assignments, keys and accounts are left out
of the package even if a build folder holds them.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import zipfile

REPO = "kaneki654/FBVenoison"
# Never packaged: per-installation state and secrets.
PRIVATE_NAMES = {
    "boxes.json", "update_config.json", "poison_private.json",
    "venom_ai.json", "venom_accounts.json", "venom_workspaces.json",
    "venom_update.json", "venom_debug.log",
}
_VERSION_RE = re.compile(r"^\d+(?:\.\d+){0,3}$")


def package_suite(build_dir, out_dir, version, notes=""):
    build = Path(build_dir)
    if not build.is_dir() or not any(build.iterdir()):
        raise SystemExit(f"Build folder is missing or empty: {build}")
    if not _VERSION_RE.fullmatch(version):
        raise SystemExit(f"Version must look like 3.0.1, got {version!r}")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    package = out / f"FBVenoison-{version}.zip"
    skipped = []
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(build.rglob("*")):
            if not path.is_file():
                continue
            if path.name in PRIVATE_NAMES or path.name.startswith(".update-"):
                skipped.append(path.relative_to(build).as_posix())
                continue
            archive.write(path, (Path("FBVenoison") / path.relative_to(build)).as_posix())
    digest = hashlib.sha256()
    with open(package, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    manifest = {
        "version": version,
        "url": f"https://github.com/{REPO}/releases/download/v{version}/{package.name}",
        "sha256": digest.hexdigest(),
        "notes": (notes or "").strip() or f"FBVenoison {version}",
        "size": package.stat().st_size,
        "published": datetime.datetime.now(datetime.timezone.utc)
                     .replace(microsecond=0).isoformat(),
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (out / "notes.txt").write_text(manifest["notes"] + "\n", encoding="utf-8")
    return package, manifest, skipped


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("build_dir", help="the built suite folder, e.g. release/FBVenoison")
    parser.add_argument("--out", default="release", help="where the zip and manifest.json go")
    parser.add_argument("--version", default=None, help="defaults to version.VERSION")
    parser.add_argument("--notes", default=os.environ.get("NOTES", ""))
    args = parser.parse_args(argv)
    version = args.version
    if version is None:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import version as suite_version
        version = suite_version.VERSION
    package, manifest, skipped = package_suite(args.build_dir, args.out, version, args.notes)
    print(f"package : {package} ({manifest['size']} bytes)")
    print(f"sha256  : {manifest['sha256']}")
    print(f"manifest: {Path(args.out) / 'manifest.json'}")
    print(f"url     : {manifest['url']}")
    if skipped:
        print("left out private files: " + ", ".join(skipped))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
