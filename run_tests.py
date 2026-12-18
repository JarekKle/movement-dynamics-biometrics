import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent

if __name__ == "__main__":
    os.chdir(ROOT)
    sys.exit(pytest.main(["-v"] + sys.argv[1:]))