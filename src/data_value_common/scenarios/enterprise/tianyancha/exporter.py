"""天眼查手工上传批次导出器。"""

import logging
import os
import shutil
import time
from pathlib import Path
from typing import List, Union

import pandas as pd
import xlwt

logger = logging.getLogger(__name__)


class TianyanchaBatchExporter:
    """天眼查手工批次导出器。

    负责将企业名单切分并导出为旧版 .xls (biff8) 格式，
    以彻底规避天眼查网页端上传最新版 .xlsx 文件时可能触发的解析 Bug。
    """

    def __init__(
        self,
        output_dir: Union[str, Path],
        backup_dir: Union[str, Path],
        batch_size: int = 5000,
    ):
        self.output_dir = Path(output_dir)
        self.backup_dir = Path(backup_dir)
        self.batch_size = batch_size

        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def archive_existing_files(self) -> None:
        """归档输出目录下已有的导出文件到备份目录。"""
        for file_path in self.output_dir.iterdir():
            if file_path.is_file() and file_path.suffix in (".xls", ".xlsx"):
                try:
                    timestamp = time.strftime("%Y%m%d_%H%M%S")
                    new_name = f"{file_path.stem}_{timestamp}{file_path.suffix}"
                    target_path = self.backup_dir / new_name
                    shutil.move(str(file_path), str(target_path))
                    logger.info("已归档旧文件至: %s", target_path.name)
                except Exception as e:
                    logger.warning("归档文件 %s 失败: %s", file_path.name, e)

    def export(
        self, enterprises: List[str], archive_old: bool = False
    ) -> List[str]:
        """导出企业名称列表为多个批次 Excel 文件。

        Args:
            enterprises: 企业名称列表。
            archive_old: 若为 True，则在导出前将输出目录下的旧文件移动到备份目录。默认为 False。

        Returns:
            生成的 Excel 文件路径列表。
        """
        if archive_old:
            self.archive_existing_files()

        # 过滤空值，保持顺序
        s = pd.Series(list(enterprises)).fillna("").astype(str).str.strip()
        s = s[s != ""]
        valid_data = s.tolist()

        file_paths = []
        if not valid_data:
            logger.info("没有需要导出的企业数据")
            return file_paths

        for i in range(0, len(valid_data), self.batch_size):
            batch_num = i // self.batch_size + 1
            batch_data = valid_data[i : i + self.batch_size]

            end_idx = min(i + self.batch_size, len(valid_data))
            filename = f"企业名称_批次{batch_num}_{i+1}_to_{end_idx}.xls"
            filepath = self.output_dir / filename

            try:
                workbook = xlwt.Workbook(encoding="utf-8")
                worksheet = workbook.add_sheet("Sheet1")

                # 设置列宽为约 35 字符
                worksheet.col(0).width = 256 * 35

                # 设置为纯文本，防止数字变成科学计数法
                style_data = xlwt.XFStyle()
                style_data.num_format_str = "@"

                for row_idx, value in enumerate(batch_data):
                    worksheet.write(row_idx, 0, value, style_data)

                workbook.save(str(filepath))

                # 放开权限便于在 Windows/WSL 中相互操作
                try:
                    os.chmod(str(filepath), 0o666)
                except Exception as chmod_e:
                    logger.warning("设置文件权限失败: %s", chmod_e)

                logger.info(
                    "批次 %d 已导出: %s (%d 条记录)",
                    batch_num,
                    filepath.name,
                    len(batch_data),
                )
                file_paths.append(str(filepath))

            except Exception as e:
                logger.error("批次 %d 导出失败: %s", batch_num, e)

        return file_paths
