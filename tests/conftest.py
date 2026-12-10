import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "skills" / "find-programs" / "scripts"))

FIXTURES = Path(__file__).parent / "fixtures"
