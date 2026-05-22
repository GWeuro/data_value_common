import os
import pytest
import xlrd
from pathlib import Path

from data_value_common.scenarios.enterprise.tianyancha import TianyanchaBatchExporter


def test_exporter_empty_list(tmp_path):
    output_dir = tmp_path / "export"
    backup_dir = tmp_path / "backup"
    exporter = TianyanchaBatchExporter(output_dir, backup_dir)
    
    files = exporter.export([])
    assert len(files) == 0
    assert not any(output_dir.iterdir())


def test_exporter_splits_batches(tmp_path):
    output_dir = tmp_path / "export"
    backup_dir = tmp_path / "backup"
    exporter = TianyanchaBatchExporter(output_dir, backup_dir, batch_size=2)
    
    names = ["企业A", "企业B", "企业C", "", "企业D"]
    files = exporter.export(names)
    
    # 4 valid names, batch_size=2 -> 2 files
    assert len(files) == 2
    
    # Check if files actually exist and are readable by xlrd
    for f_path in files:
        assert Path(f_path).exists()
        wb = xlrd.open_workbook(f_path)
        sheet = wb.sheet_by_index(0)
        assert sheet.nrows > 0


def test_exporter_archive_behavior(tmp_path):
    output_dir = tmp_path / "export"
    backup_dir = tmp_path / "backup"
    exporter = TianyanchaBatchExporter(output_dir, backup_dir, batch_size=5)
    
    # Run once
    exporter.export(["旧企业A"])
    assert len(list(output_dir.glob("*.xls"))) == 1
    assert len(list(backup_dir.glob("*.xls"))) == 0
    
    # Run twice without archive_old, use two items so filename is different
    exporter.export(["新企业B", "新企业C"])
    assert len(list(output_dir.glob("*.xls"))) == 2
    assert len(list(backup_dir.glob("*.xls"))) == 0
    
    # Run thrice WITH archive_old, use three items
    exporter.export(["最新企业D", "最新企业E", "最新企业F"], archive_old=True)
    assert len(list(output_dir.glob("*.xls"))) == 1  # Only the newest one remains
    assert len(list(backup_dir.glob("*.xls"))) == 2  # The previous 2 were archived
