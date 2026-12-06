#!/usr/bin/env python3
"""
Capture hook for hook discovery.

Reads all stdin, appends it raw (pretty-printed) to spike/captured/<event>-<timestamp>.json,
prints nothing, exits 0. No other behavior.
"""

import json
import sys
from datetime import datetime
from pathlib import Path


def main() -> int:
    try:
        raw_input = sys.stdin.read()
        if not raw_input.strip():
            return 0

        input_data = json.loads(raw_input)
    except json.JSONDecodeError:
        return 0
    except Exception:
        return 0

    # Determine event type from hook input
    event_type = input_data.get("hook_event_name", "unknown")

    # Create output directory
    capture_dir = Path(__file__).parent / "captured"
    capture_dir.mkdir(parents=True, exist_ok=True)

    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    filename = f"{event_type}-{timestamp}.json"
    filepath = capture_dir / filename

    # Write pretty-printed JSON
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(input_data, f, indent=2, ensure_ascii=False)

    return 0


if __name__ == "__main__":
    sys.exit(main())