# 让 pytest 无论从哪里启动都能 import backend / evaluation / rag（项目根进 sys.path）。
# 同时把测试数据库指向临时文件，避免 pytest 写入开发库、污染评测工作台与产品埋点。
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

_TEST_DB = Path(tempfile.gettempdir()) / "datainsight_studio_pytest.db"
_TEST_DB.unlink(missing_ok=True)
os.environ["DI_DB_PATH"] = str(_TEST_DB)

sys.path.insert(0, str(Path(__file__).resolve().parent))
