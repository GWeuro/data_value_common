from unittest.mock import Mock, patch
import pytest
import pandas as pd
from requests.exceptions import RequestException

from data_value_common.scenarios.enterprise.tianyancha import TianyanchaAPIClient


def test_client_no_token():
    client = TianyanchaAPIClient(token=None)
    # mock os.getenv to return None just in case
    with patch("os.getenv", return_value=None):
        client = TianyanchaAPIClient(token=None)
        res = client.get_base_info("百度")
        assert res.get("error") == "未提供 API Token"


@patch("data_value_common.scenarios.enterprise.tianyancha.client.requests.Session.get")
def test_client_api_success(mock_get):
    mock_resp = Mock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "error_code": 0,
        "result": {
            "name": "北京百度网讯科技有限公司",
            "creditCode": "91110000802100433B",
            "industryAll": {
                "category": "信息传输、软件和信息技术服务业",
            }
        }
    }
    mock_get.return_value = mock_resp

    client = TianyanchaAPIClient(token="fake_token")
    res = client.get_base_info("百度")
    assert res["success"] is True
    assert res["data"]["name"] == "北京百度网讯科技有限公司"

    # Test parser
    parsed = client.parse_api_result("百度", res["data"])
    assert parsed["原文件导入名称"] == "百度"
    assert parsed["系统匹配企业名称"] == "北京百度网讯科技有限公司"
    assert parsed["统一社会信用代码"] == "91110000802100433B"
    assert parsed["国标行业门类"] == "信息传输、软件和信息技术服务业"


@patch("data_value_common.scenarios.enterprise.tianyancha.client.requests.Session.get")
def test_client_api_unmatched(mock_get):
    mock_resp = Mock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "error_code": 300000,
        "reason": "未匹配到相关企业"
    }
    mock_get.return_value = mock_resp

    client = TianyanchaAPIClient(token="fake_token")
    res = client.get_base_info("火星公司")
    assert res["success"] is True
    assert res["data"] is None
    assert "未匹配" in res["reason"]

    parsed = client.parse_api_result("火星公司", res["data"])
    assert parsed["原文件导入名称"] == "火星公司"
    assert parsed["系统匹配企业名称"] == "未匹配到相关企业"
    assert parsed["统一社会信用代码"] == "-"


@patch("data_value_common.scenarios.enterprise.tianyancha.client.requests.Session.get")
def test_client_http_and_network_error(mock_get):
    # HTTP Error
    mock_resp = Mock()
    mock_resp.status_code = 500
    mock_resp.text = "Internal Server Error"
    mock_get.return_value = mock_resp
    
    client = TianyanchaAPIClient(token="fake_token")
    res = client.get_base_info("百度")
    assert res.get("error") == "HTTP 500"

    # Network Error
    mock_get.side_effect = RequestException("Timeout")
    res = client.get_base_info("百度")
    assert "网络异常" in res.get("error")


@patch.object(TianyanchaAPIClient, "get_base_info")
def test_process_enterprise_list(mock_get_base_info):
    # First success, second error
    mock_get_base_info.side_effect = [
        {"success": True, "data": {"name": "公司A"}},
        {"error": "接口限流"}
    ]

    client = TianyanchaAPIClient(token="fake_token", rate_limit_interval=0)
    df = client.process_enterprise_list(["企业A", "企业B", "企业C"])
    
    # Should stop after the error and only contain 企业A
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 1
    assert df.iloc[0]["原文件导入名称"] == "企业A"
    assert df.iloc[0]["系统匹配企业名称"] == "公司A"
