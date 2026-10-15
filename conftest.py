# 让 pytest 无论从哪里启动都能 import backend / evaluation / rag（项目根进 sys.path）。
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
