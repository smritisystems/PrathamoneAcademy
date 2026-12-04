#!/usr/bin/env python3
# /**
#  * @file        verify_release_policy.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      scripts.verify_release_policy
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
#  * @description SSOT CLI wrapper delegating release policy audit to installer/verify_release_policy.py.
#  */

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from installer.verify_release_policy import PolicyAuditor, main

__all__ = ["PolicyAuditor", "main"]

if __name__ == "__main__":
    main()
