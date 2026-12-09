"""Operator entry point, kept under this name for deployed images and scripts (python -m tulporgo_core.manage)."""

import sys

from tulporgo_core.infrastructure.manage import main

if __name__ == "__main__":
    sys.exit(main())
