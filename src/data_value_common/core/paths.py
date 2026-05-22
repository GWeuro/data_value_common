"""路径与备份命名工具。"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path


def make_backup_path(
    original: str | Path,
    *,
    suffix: str = "",
    timestamp_fmt: str = "%Y%m%d_%H%M%S",
) -> Path:
    """基于原始路径生成带时间戳的备份路径。

    示例::

        make_backup_path("data/report.xlsx")
        # -> Path("data/report_20260521_100000.xlsx")

        make_backup_path("data/report.xlsx", suffix="_bak")
        # -> Path("data/report_bak_20260521_100000.xlsx")

    Args:
        original: 原始文件路径。
        suffix: 可选的额外后缀，插入在时间戳之前。
        timestamp_fmt: 时间戳格式，默认 ``%Y%m%d_%H%M%S``。

    Returns:
        带时间戳的新路径，与原始文件同目录、同扩展名。
    """
    p = Path(original)
    ts = datetime.now().strftime(timestamp_fmt)
    new_name = f"{p.stem}{suffix}_{ts}{p.suffix}"
    return p.parent / new_name
