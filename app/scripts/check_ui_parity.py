import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai_language_tutor.languages.registry import validate_ui_parity


def main() -> int:
    issues = validate_ui_parity()
    if not issues:
        return 0
    for issue in issues:
        sys.stdout.write(f"{issue}\n")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
