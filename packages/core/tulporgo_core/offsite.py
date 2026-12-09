"""Operator entry point, kept under this name for deployed images and scripts (python -m tulporgo_core.offsite).

The implementation lives in tulporgo_core.infrastructure.offsite.
"""

import sys

from tulporgo_core.infrastructure.offsite import main

if __name__ == "__main__":
    sys.exit(main())
