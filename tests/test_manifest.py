"""Check demo and data files against the baseline SHA-256 manifest."""

from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_manifest_covers_and_matches_demo_and_data():
    entries = {}
    for line in (ROOT / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        digest, path = line.split("  ", 1)
        assert path not in entries
        entries[path] = digest

    paths = sorted([*ROOT.glob("demo/*.npz"), *ROOT.glob("data/*.csv")])
    assert paths
    expected = {path.relative_to(ROOT).as_posix() for path in paths}
    assert {name for name in entries if name.startswith(("demo/", "data/"))} == expected
    for path in paths:
        name = path.relative_to(ROOT).as_posix()
        content = path.read_bytes()
        if path.suffix == ".csv":
            content = content.replace(b"\r\n", b"\n")
        assert sha256(content).hexdigest() == entries[name], name

