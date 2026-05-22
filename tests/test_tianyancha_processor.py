import os
import zipfile
import pandas as pd
import pytest
from datetime import datetime, timedelta
from pathlib import Path

from data_value_common.scenarios.enterprise.tianyancha import TianyanchaReportProcessor


@pytest.fixture
def processor(tmp_path):
    download_dir = tmp_path / "downloads"
    backup_dir = tmp_path / "backup"
    return TianyanchaReportProcessor(download_dir, backup_dir, retention_days=10)


def create_dummy_excel(path, data_list, ext=".xlsx"):
    df = pd.DataFrame(data_list)
    # The processor expects header=1 (meaning it reads from row 1, skipping row 0)
    # So we write a dummy top row, and then the actual header
    # But pd.to_excel doesn't easily write a dummy first row if we just output df.
    # Let's manually write it.
    
    if ext == ".xlsx":
        # write row 0 as empty, row 1 as header
        with pd.ExcelWriter(path, engine='openpyxl') as writer:
            df.to_excel(writer, startrow=1, index=False)
    else:
        # xlwt for .xls
        import xlwt
        wb = xlwt.Workbook()
        ws = wb.add_sheet('Sheet1')
        for col_idx, col_name in enumerate(df.columns):
            ws.write(1, col_idx, col_name)
        for row_idx, row in enumerate(df.itertuples(index=False), start=2):
            for col_idx, value in enumerate(row):
                ws.write(row_idx, col_idx, value)
        wb.save(path)


def test_processor_reads_xlsx_and_xls(processor):
    dl_dir = processor.download_dir
    
    data1 = [{"原文件导入名称": "企业A", "统一社会信用代码": "111"}]
    data2 = [{"原文件导入名称": "企业B", "统一社会信用代码": "222"}]
    
    create_dummy_excel(dl_dir / "report1.xlsx", data1, ".xlsx")
    create_dummy_excel(dl_dir / "report2.xls", data2, ".xls")
    
    df = processor.process_all_files()
    assert len(df) == 2
    assert set(df["原文件导入名称"].tolist()) == {"企业A", "企业B"}
    
    # Both files should be moved to backup
    assert len(list(processor.backup_dir.iterdir())) == 2
    assert len(list(processor.download_dir.iterdir())) == 0


def test_processor_extracts_zip(processor):
    dl_dir = processor.download_dir
    
    data = [{"原文件导入名称": "企业C", "统一社会信用代码": "333"}]
    excel_path = dl_dir / "inner.xlsx"
    create_dummy_excel(excel_path, data, ".xlsx")
    
    zip_path = dl_dir / "report.zip"
    with zipfile.ZipFile(zip_path, 'w') as z:
        z.write(excel_path, "inner.xlsx")
    
    # remove the original excel so only zip remains
    excel_path.unlink()
    
    df = processor.process_all_files()
    assert len(df) == 1
    assert df.iloc[0]["原文件导入名称"] == "企业C"
    
    # Zip should be moved to backup
    assert (processor.backup_dir / "report.zip").exists()
    assert len(list(processor.download_dir.iterdir())) == 0


def test_processor_zip_slip_protection(processor, caplog):
    dl_dir = processor.download_dir
    zip_path = dl_dir / "malicious.zip"
    
    with zipfile.ZipFile(zip_path, 'w') as z:
        # Create a malicious entry
        z.writestr("../../../../../../../../../../../tmp/evil.txt", "evil")
        
    processor.process_all_files()
    
    # The log should contain a warning
    assert "发现不安全的 Zip 路径穿越" in caplog.text


def test_processor_deduplicates_and_prioritizes_credit_code(processor):
    dl_dir = processor.download_dir
    
    # 企业D has two rows, one with credit code, one without
    data = [
        {"原文件导入名称": "企业D", "统一社会信用代码": "-"},
        {"原文件导入名称": "企业D", "统一社会信用代码": "444"},
        {"原文件导入名称": "企业E", "统一社会信用代码": "555"},
    ]
    create_dummy_excel(dl_dir / "report.xlsx", data, ".xlsx")
    
    df = processor.process_all_files()
    assert len(df) == 2
    # Ensure 企业D kept the one with credit code 444
    d_row = df[df["原文件导入名称"] == "企业D"].iloc[0]
    assert d_row["统一社会信用代码"] == "444"


def test_cleanup_old_backups(processor):
    backup_dir = processor.backup_dir
    
    # Create an old file
    old_file = backup_dir / "old.xlsx"
    old_file.touch()
    old_time = (datetime.now() - timedelta(days=20)).timestamp()
    os.utime(old_file, (old_time, old_time))
    
    # Create a new file
    new_file = backup_dir / "new.xlsx"
    new_file.touch()
    
    processor.cleanup_old_backups()
    
    # Old file should be deleted, new file should remain
    assert not old_file.exists()
    assert new_file.exists()


def test_zip_with_corrupt_excel_stays_in_download(processor):
    """zip 内存在无法读取的 Excel 时，原 zip 不应被移动到备份目录。"""
    dl_dir = processor.download_dir

    # 创建一个 zip，内部包含一个损坏的 xlsx
    corrupt_excel = dl_dir / "corrupt.xlsx"
    corrupt_excel.write_bytes(b"this is not a valid excel file")

    zip_path = dl_dir / "bad_report.zip"
    with zipfile.ZipFile(zip_path, "w") as z:
        z.write(corrupt_excel, "corrupt.xlsx")
    corrupt_excel.unlink()

    processor.process_all_files()

    # zip 应保留在下载目录，不进入备份
    assert zip_path.exists()
    assert not (processor.backup_dir / "bad_report.zip").exists()


def test_standalone_corrupt_excel_stays_in_download(processor):
    """独立的损坏 Excel 文件不应被移动到备份目录。"""
    dl_dir = processor.download_dir

    corrupt_file = dl_dir / "broken.xlsx"
    corrupt_file.write_bytes(b"not excel content")

    processor.process_all_files()

    # 损坏文件应保留在下载目录
    assert corrupt_file.exists()
    assert not (processor.backup_dir / "broken.xlsx").exists()
