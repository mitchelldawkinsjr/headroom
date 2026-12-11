#!/usr/bin/env python3
"""Headroom entry point. The code lives in the headroom/ package next to this file; run with --help for usage."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from headroom.render import main

if __name__ == '__main__':
    sys.exit(main())
