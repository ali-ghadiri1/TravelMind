"""Build the reviewed source archive without copying working logs or credentials."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "submission-manifest.json"


def main():
    allowed = json.loads(MANIFEST.read_text(encoding="utf-8"))
    files = {"submission-manifest.json": MANIFEST.read_bytes()}
    for name, digest in allowed.items():
        path = ROOT / name
        if (path.resolve().parent != path.parent or path.is_symlink()
                or not path.resolve().is_relative_to(ROOT) or not path.is_file()
                or name.startswith(("traces/", "evals/runs/", ".venv/", ".git/"))
                or (path.name.startswith(".env") and name != ".env.example")):
            raise SystemExit(f"Unexpected or missing submission path: {name}")
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != digest:
            raise SystemExit(f"Changed after review: {name}. Inspect before packaging.")
        files[name] = content
    out = ROOT/"dist"/"TravelMind-0.15.0.zip"
    out.parent.mkdir(exist_ok=True)
    if out.exists():
        raise SystemExit(f"Keep the existing archive or move it first: {out}")
    with ZipFile(out, "x", ZIP_DEFLATED) as bundle:
        for name, content in sorted(files.items()):
            bundle.writestr("TravelMind/"+name, content)
    with ZipFile(out) as bundle:
        if bundle.testzip() is not None:
            raise SystemExit("Archive check failed")
    print(f"Verified {len(files)} files in {out}")


if __name__ == "__main__":
    main()
