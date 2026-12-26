#!/usr/bin/env python3
"""Write dist/SHA256SUMS, which install.sh checks the download against."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path


def main(dist: Path) -> int:
    files = sorted(p for p in dist.iterdir() if p.suffix in (".pyz", ".whl", ".gz"))
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files]
    (dist / "SHA256SUMS").write_bytes("".join(lines).encode())
    print("".join(lines), end="")
    return 0 if files else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "dist"))
