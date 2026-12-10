"""Check data/programs.json against the contract. Used by CI.

    python -m pipeline.validate
"""

from __future__ import annotations

import sys
from collections import Counter

from pydantic import ValidationError

from .models import load_feed


def main() -> int:
    try:
        feed = load_feed()
    except ValidationError as e:
        print("programs.json does not match the contract:\n", e, file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"programs.json is invalid: {e}", file=sys.stderr)
        return 1
    ps = feed.programs
    loan_words = ("قرض", "قروض", "loan")
    loans = [p.id for p in ps if "loan" in p.support_kinds
             or any(w in (p.support or "").lower() for w in loan_words)]
    if loans:
        print("Loan programs are kept out of the list until the owner reviews them "
              "(see CONTRIBUTING.md):", ", ".join(loans), file=sys.stderr)
        return 1
    print(f"OK: {len(ps)} programs")
    print("scope:", dict(Counter(p.scope for p in ps)))
    print("verification:", dict(Counter(p.verification.status for p in ps)))
    print("open_to_non_residents:", dict(Counter(p.open_to_non_residents for p in ps)))
    print("without url:", sum(1 for p in ps if not p.url))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
