"""天眼查下载报告处理器。"""

import logging
import os
import shutil
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Union

import pandas as pd

logger = logging.getLogger(__name__)


class TianyanchaReportProcessor:
    """天眼查下载报告处理器。

    负责扫描手工下载的 Zip 或 Excel 报告，自动解压、提取并合并清洗数据。
    完全与特定业务数据库和诊断逻辑解耦。
    """

    def __init__(
        self,
        download_dir: Union[str, Path],
        backup_dir: Union[str, Path],
        retention_days: int = 90,
    ):
        self.download_dir = Path(download_dir)
        self.backup_dir = Path(backup_dir)
        self.retention_days = retention_days

        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def _is_safe_path(self, target_dir: str, target_path: str) -> bool:
        """防止 Zip Slip 路径穿越攻击。"""
        return os.path.abspath(target_path).startswith(os.path.abspath(target_dir))

    def process_all_files(self) -> pd.DataFrame:
        """扫描并处理所有下载的报告文件。

        Returns:
            清洗与去重后的统一 DataFrame。
        """
        all_data = []

        for file in list(self.download_dir.iterdir()):
            if not file.is_file():
                continue

            if file.suffix.lower() == ".zip":
                extract_dir = self.download_dir / file.stem
                extract_dir.mkdir(parents=True, exist_ok=True)
                
                try:
                    with zipfile.ZipFile(file, "r") as z:
                        for info in z.infolist():
                            # 安全校验，防止 zip 路径穿越
                            extracted_path = extract_dir / info.filename
                            if not self._is_safe_path(str(extract_dir), str(extracted_path)):
                                logger.warning("发现不安全的 Zip 路径穿越: %s，已跳过", info.filename)
                                continue
                            z.extract(info, extract_dir)
                except Exception as e:
                    logger.error("解压 %s 失败: %s", file.name, e)
                    shutil.rmtree(extract_dir, ignore_errors=True)
                    continue

                zip_success = True
                for exc in sorted(extract_dir.rglob("*.xls*")):
                    try:
                        engine = "xlrd" if exc.suffix.lower() == ".xls" else "openpyxl"
                        df = pd.read_excel(exc, header=1, engine=engine)
                        if not df.empty:
                            logger.info("读取: %s，%d 行", exc.name, len(df))
                            all_data.append(df)
                    except Exception as e:
                        logger.error("读取 Excel %s 失败: %s", exc.name, e)
                        zip_success = False

                # 清理临时解压目录
                shutil.rmtree(extract_dir, ignore_errors=True)

                # 只有全部 Excel 读取成功时才移动原 zip 到备份
                if zip_success:
                    shutil.move(str(file), str(self.backup_dir / file.name))
                    logger.info("zip 处理完毕，已移至备份: %s", file.name)
                else:
                    logger.warning("zip %s 内部分文件读取失败，保留在下载目录供重试", file.name)

            elif file.suffix.lower() in [".xlsx", ".xls"]:
                try:
                    engine = "xlrd" if file.suffix.lower() == ".xls" else "openpyxl"
                    df = pd.read_excel(file, header=1, engine=engine)
                    if not df.empty:
                        logger.info("读取: %s，%d 行", file.name, len(df))
                        all_data.append(df)
                except Exception as e:
                    logger.error("读取 Excel %s 失败: %s，保留在下载目录供重试", file.name, e)
                    continue
                
                shutil.move(str(file), str(self.backup_dir / file.name))
                logger.info("文件处理完毕，已移至备份: %s", file.name)

        if not all_data:
            return pd.DataFrame()

        combined = pd.concat(all_data, ignore_index=True)
        raw_count = len(combined)

        # 按"原文件导入名称"去重，优先保留非空的信用代码行
        dedup_col = "原文件导入名称"
        if dedup_col in combined.columns:
            has_code = combined.get("统一社会信用代码", pd.Series(dtype=str))
            combined["_sort_key"] = has_code.apply(
                lambda x: 0 if (pd.notna(x) and str(x).strip() not in ["", "-"]) else 1
            )
            combined = combined.sort_values("_sort_key").drop(columns=["_sort_key"])
            combined = combined.drop_duplicates(subset=[dedup_col], keep="first")
            combined = combined.reset_index(drop=True)
            
            dedup_count = len(combined)
            logger.info("去重完成: %d → %d 条（移除 %d 条重复记录）", raw_count, dedup_count, raw_count - dedup_count)
        else:
            logger.warning("未找到列 '%s'，跳过去重步骤", dedup_col)

        return combined

    def cleanup_old_backups(self) -> None:
        """清理超过保留期的历史备份文件。"""
        cutoff = datetime.now() - timedelta(days=self.retention_days)
        for f in self.backup_dir.iterdir():
            if f.is_file() and datetime.fromtimestamp(f.stat().st_mtime) < cutoff:
                try:
                    f.unlink()
                    logger.info("已清理过期备份: %s", f.name)
                except Exception as e:
                    logger.warning("清理文件 %s 失败: %s", f.name, e)
