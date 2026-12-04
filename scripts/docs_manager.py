#!/usr/bin/env python3
# /**
#  * @file        docs_manager.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      scripts.docs_manager
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-12-04
#  * @updated     2026-12-04
#  *
#  * @description SSOT CLI entrypoint forwarding documentation validation/reindexing commands to tools/docs_manager.py.
#  */

import runpy
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TARGET_SCRIPT = REPO_ROOT / "tools" / "docs_manager.py"

if __name__ == "__main__":
    sys.argv[0] = str(TARGET_SCRIPT)
    runpy.run_path(str(TARGET_SCRIPT), run_name="__main__")
