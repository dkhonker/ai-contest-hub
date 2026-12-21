"""Verify integrity of protected 加速科学 (Accelerated Science) · 算法空间站 brand assets."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EXPECTED_SHA256 = {
    "assets/brand-horizontal.png": "531e20802c7d5ac1a002b0c6f776265d5c68d3152fe579ef916c20017a1af517",
    "assets/brand-mark.png": "3bd5fdb7d3a1e852ab53b88ea6f130e7c5369a906a9c9617f4cbffa2e78be846",
    "assets/brand-square.png": "67e3845ede4ba9fc253f03789ffd53393de3ef2f878259a63826b13ccbc131ea",
    "assets/brand-square-dark.png": "873c4865a8f735cc691d5e37fd7b93a96f15d4c806a621c4dee382d6b9273d9a",
}

REQUIRED_IN_HTML = [
    "assets/brand-horizontal.png",
    "assets/brand-mark.png",
    "assets/brand-square.png",
    "加速科学",
    "Accelerated Science",
    "算法空间站",
]

REQUIRED_IN_JS = [
    "算法空间站",
    "Accelerated Science",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    errors: list[str] = []

    for rel, expected in EXPECTED_SHA256.items():
        p = ROOT / rel
        if not p.exists():
            errors.append(f"Missing protected logo file: {rel}")
            continue
        actual = sha256(p)
        if actual != expected:
            errors.append(f"Modified protected logo file: {rel} (expected {expected[:12]}, got {actual[:12]})")

    if not (ROOT / "NOTICE").exists():
        errors.append("Missing required trademark NOTICE file")

    html = (ROOT / "index.html").read_text(encoding="utf-8") if (ROOT / "index.html").exists() else ""
    for token in REQUIRED_IN_HTML:
        if token not in html:
            errors.append(f"Missing required brand reference in index.html: {token}")

    js = (ROOT / "assets/app.js").read_text(encoding="utf-8") if (ROOT / "assets/app.js").exists() else ""
    for token in REQUIRED_IN_JS:
        if token not in js:
            errors.append(f"Missing required brand attribution in assets/app.js: {token}")

    if errors:
        print("BRAND INTEGRITY CHECK FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("OK: All protected 加速科学 · 算法空间站 brand assets and attributions verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
