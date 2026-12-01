#!/usr/bin/env python3
"""Antigravity Stop hook: keeps authorized BAG2JP work going without partial pauses."""

import json
import sys


def main() -> int:
    raw = sys.stdin.read().strip()
    data = {}
    if raw:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = {}

    # Safety guard: if Antigravity already retried via stop hook once, allow stop.
    if data.get("stop_hook_active"):
        return 0

    print(
        json.dumps(
            {
                "decision": "continue",
                "reason": (
                    "Continúa con el siguiente paso autorizado del plan activo "
                    "(AGENTS.md / plans/pending/online-native-lobby.md) sin pausas "
                    "hasta completar o requerir al owner."
                ),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
