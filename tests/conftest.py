import os
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
FIX = SKILL / "tests" / "fixtures"


def powerpoint_available() -> bool:
    return Path("/Applications/Microsoft PowerPoint.app").exists() and not os.environ.get("CPS_SKIP_POWERPOINT")


requires_powerpoint = pytest.mark.skipif(not powerpoint_available(), reason="Microsoft PowerPoint for Mac not available")


@pytest.fixture
def fixtures():
    return FIX


@pytest.fixture
def skill():
    return SKILL
