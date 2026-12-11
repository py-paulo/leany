import subprocess
import sys
from pathlib import Path


def interpreter(root: Path) -> str:
    candidates = (
        root / "venv" / "Scripts" / "python.exe",
        root / "venv" / "bin" / "python",
    )
    for path in candidates:
        if path.is_file():
            return str(path)
    return sys.executable


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    python = interpreter(root)
    for folder in ("scraping", "web"):
        completed = subprocess.run(
            [python, "-m", "unittest", "discover", "-s", "tests"],
            cwd=root / folder,
        )
        if completed.returncode != 0:
            return completed.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
