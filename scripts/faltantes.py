from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.jarvis_common import assert_not_root

REQUIRED_SECRETS = ("OPENROUTER_API_KEY", "RESEND_API_KEY")
REQUIRED_VARIABLES = ("RESEND_FROM_EMAIL",)
OPTIONAL_SECRETS = ("GEMINI_API_KEY", "GROQ_API_KEY", "HF_TOKEN")


def inspect_environment(environ=None) -> dict:
    values = os.environ if environ is None else environ
    return {
        "missing_secrets": [name for name in REQUIRED_SECRETS if not values.get(name)],
        "missing_variables": [name for name in REQUIRED_VARIABLES if not values.get(name)],
        "optional_secrets_configured": [
            name for name in OPTIONAL_SECRETS if values.get(name)
        ],
    }


def main() -> int:
    assert_not_root()
    result = inspect_environment()
    print(json.dumps(result, ensure_ascii=False))
    return 0 if not result["missing_secrets"] and not result["missing_variables"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
