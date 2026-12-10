"""Copy data/programs.json into the find-programs skill.

The skill folder must be self-contained, so it still works when someone
uploads only that folder to Claude (without the rest of the repository).

    python -m pipeline.sync_skill_data
"""

from __future__ import annotations

import shutil

from .models import FEED_PATH, ROOT, load_feed

TARGET = ROOT / "skills" / "find-programs" / "data" / "programs.json"


def main() -> int:
    load_feed()  # refuse to copy an invalid feed
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(FEED_PATH, TARGET)
    print(f"copied {FEED_PATH.relative_to(ROOT)} -> {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
