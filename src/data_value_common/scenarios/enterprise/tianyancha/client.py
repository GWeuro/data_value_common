"""天眼查 API 客户端。"""

import logging
import os
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd
import requests

logger = logging.getLogger(__name__)


class TianyanchaAPIClient:
    """天眼查 API 客户端。

    提供独立的企业基础信息查询能力，不依赖具体项目的数据库配置和运行环境。
    """

    def __init__(
        self,
        token: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: int = 15,
        session: Optional[requests.Session] = None,
        rate_limit_interval: float = 0.15,
    ):
        self.token = token or os.getenv("TIANYANCHA_API_TOKEN")
        self.base_url = base_url or "https://open.api.tianyancha.com/services/open/ic/baseinfo/normal"
        self.timeout = timeout
        self.session = session or requests.Session()
        self.rate_limit_interval = rate_limit_interval
        
        if self.token:
            self.session.headers.update({"Authorization": self.token})

    def _format_time(self, ts: Any) -> Optional[str]:
        if not ts or str(ts) == "None":
            return None
        try:
            return time.strftime("%Y-%m-%d", time.localtime(int(ts) / 1000))
        except Exception:
            return str(ts)

    def get_base_info(self, keyword: str) -> Dict[str, Any]:
        """查询单个企业的基础信息。

        Args:
            keyword: 企业名称、统一社会信用代码或注册号。

        Returns:
            Dict 包含状态与数据。
            成功时：{"success": True, "data": dict}
            未匹配时：{"success": True, "data": None, "reason": str}
            失败时：{"error": str}
        """
        if not self.token:
            logger.error("未配置 TIANYANCHA_API_TOKEN")
            return {"error": "未提供 API Token"}

        params = {"keyword": keyword}
        try:
            res = self.session.get(self.base_url, params=params, timeout=self.timeout)
            if res.status_code != 200:
                logger.error("API 请求失败 HTTP %d - %s", res.status_code, res.text)
                return {"error": f"HTTP {res.status_code}"}

            data = res.json()
            error_code = data.get("error_code", -1)

            if error_code == 0:
                return {"success": True, "data": data.get("result", {})}
            elif error_code == 300000:
                return {"success": True, "data": None, "reason": "未匹配到相关企业"}
            else:
                reason = data.get("reason", "未知错误")
                logger.error("API 业务报错 [%s]: %s", error_code, reason)
                return {"error": f"接口报错 ({error_code}: {reason})"}

        except requests.exceptions.RequestException as e:
            logger.error("API 网络请求异常: %s", e)
            return {"error": f"网络异常: {str(e)}"}

    def parse_api_result(self, keyword: str, result: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """将接口返回原始数据扁平化为稳定结构的字典。"""
        if not result:
            return {
                "原文件导入名称": keyword,
                "系统匹配企业名称": "未匹配到相关企业",
                "统一社会信用代码": "-",
            }

        industry_all = result.get("industryAll") or {}
        return {
            "原文件导入名称": keyword,
            "系统匹配企业名称": result.get("name"),
            "登记状态": result.get("regStatus"),
            "统一社会信用代码": result.get("creditCode"),
            "法定代表人": result.get("legalPersonName"),
            "成立日期": self._format_time(result.get("estiblishTime")),
            "核准日期": self._format_time(result.get("approvedTime")),
            "注册资本": result.get("regCapital"),
            "实缴资本": result.get("actualCapital"),
            "电话": result.get("phoneNumber"),
            "邮箱": result.get("email"),
            "登记机关": result.get("regInstitute"),
            "企业(机构)类型": result.get("companyOrgType"),
            "纳税人识别号": result.get("taxNumber"),
            "注册号": result.get("regNumber"),
            "组织机构代码": result.get("orgNumber"),
            "营业期限": f"{self._format_time(result.get('fromTime')) or ''} 至 {self._format_time(result.get('toTime')) or '无固定期限'}",
            "国标行业门类": industry_all.get("category"),
            "国标行业大类": industry_all.get("categoryBig"),
            "国标行业中类": industry_all.get("categoryMiddle"),
            "国标行业小类": industry_all.get("categorySmall"),
            "企业规模": result.get("staffNumRange"),
            "经营范围": result.get("businessScope"),
            "企业简介": result.get("alias"),
            "所属省份": result.get("base"),
            "所属城市": result.get("city"),
            "所属区县": result.get("district"),
            "企业地址": result.get("regLocation"),
        }

    def process_enterprise_list(self, enterprises: List[str]) -> pd.DataFrame:
        """批量调用 API 获取企业信息。

        内部会根据 rate_limit_interval 进行限速。若遇到严重错误，将提前中断并返回已查到的部分。
        """
        all_data = []
        for name in enterprises:
            if not name:
                continue
            
            logger.info("查询 API: %s", name)
            res = self.get_base_info(name)
            
            if res.get("error"):
                logger.error("查询中断: %s。已停止处理剩余企业。", res["error"])
                break
                
            parsed = self.parse_api_result(name, res.get("data"))
            all_data.append(parsed)
            time.sleep(self.rate_limit_interval)

        return pd.DataFrame(all_data)

    def process_export_files(
        self, export_dir: Union[str, Path], backup_dir: Union[str, Path]
    ) -> pd.DataFrame:
        """扫描并处理所有批次查询 Excel 文件。

        处理成功的文件会被移动到备份目录。若文件处理中途出错，保留在原目录以便重试。
        """
        export_path = Path(export_dir)
        backup_path = Path(backup_dir)
        backup_path.mkdir(parents=True, exist_ok=True)

        all_data = []
        excel_files = list(export_path.glob("*.xls")) + list(export_path.glob("*.xlsx"))
        if not excel_files:
            logger.info("没有找到待处理的批次文件")
            return pd.DataFrame()

        for file_path in excel_files:
            try:
                engine = "xlrd" if file_path.suffix == ".xls" else "openpyxl"
                df = pd.read_excel(file_path, header=None, engine=engine)
                names = df[0].dropna().astype(str).str.strip().tolist()
                valid_count = len([n for n in names if n])

                logger.info("处理文件 %s, 包含 %d 家企业", file_path.name, valid_count)
                result_df = self.process_enterprise_list(names)

                if not result_df.empty:
                    all_data.append(result_df)

                if len(result_df) == valid_count:
                    timestamp = time.strftime("%Y%m%d_%H%M%S")
                    new_name = f"{file_path.stem}_{timestamp}{file_path.suffix}"
                    shutil.move(str(file_path), str(backup_path / new_name))
                    logger.info("文件 %s 处理完成，移入备份", file_path.name)
                else:
                    logger.warning("文件 %s 未完全处理，保留在原目录", file_path.name)
                    # 提前退出，避免级联错误
                    break

            except Exception as e:
                logger.error("处理文件 %s 异常: %s", file_path.name, e)
                break

        return pd.concat(all_data, ignore_index=True) if all_data else pd.DataFrame()
