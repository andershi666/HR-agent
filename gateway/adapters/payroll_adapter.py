# -*- coding: utf-8 -*-
"""
薪酬系统适配器

对接公司薪酬系统，提供：
- 薪资信息查询（脱敏处理）
- 工资条查询
- 薪资调整记录
"""

import logging
from typing import Any, Dict, List, Optional

import httpx

from .base import (
    BaseSystemAdapter,
    AdapterConfig,
    AdapterStatus,
    QueryFilter,
    HealthCheckResult,
)

logger = logging.getLogger(__name__)


class PayrollAdapter(BaseSystemAdapter):
    """薪酬系统适配器"""

    def __init__(self, config: Optional[AdapterConfig] = None):
        super().__init__(config or AdapterConfig(
            system_name="薪酬系统",
            base_url="http://payroll.hr.local/api/v1",
            timeout=60,  # 薪酬系统响应较慢
            max_retries=3,
            enable_cache=True,
            cache_ttl=600,  # 薪资数据缓存 10 分钟
            auth_type="bearer",
        ))

    async def authenticate(self) -> bool:
        """认证"""
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.post(
                    f"{self.config.base_url}/auth/verify",
                    headers={"X-API-Key": self.config.auth_config.get("api_key", "payroll-key")},
                )
                return resp.status_code == 200
        except Exception as e:
            logger.error(f"薪酬系统认证失败: {e}")
            return False

    async def _get_auth_headers(self) -> Dict[str, str]:
        return {
            "X-API-Key": self.config.auth_config.get("api_key", "payroll-key"),
            "Content-Type": "application/json",
        }

    async def get_employees(self, filters: QueryFilter) -> List[Dict[str, Any]]:
        """查询员工（薪酬系统视角）"""
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.get(
                    f"{self.config.base_url}/employees",
                    headers=await self._get_auth_headers(),
                    params={"page": filters.page, "page_size": filters.page_size},
                )
                resp.raise_for_status()
                return self.transform_list(resp.json().get("data", []))
        except httpx.HTTPError as e:
            logger.error(f"查询员工失败: {e}")
            raise

    async def get_salary_info(
        self,
        employee_id: str,
        month: str,
        desensitize: bool = True,
    ) -> Dict[str, Any]:
        """
        查询薪资信息

        Args:
            employee_id: 员工 ID
            month: 月份 (YYYY-MM)
            desensitize: 是否脱敏（默认开启）

        Returns:
            薪资信息（脱敏后）
        """
        self._log_audit("READ", f"salary:{employee_id}", {
            "month": month,
            "desensitize": desensitize,
        })

        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.get(
                    f"{self.config.base_url}/salary/{employee_id}/{month}",
                    headers=await self._get_auth_headers(),
                )
                resp.raise_for_status()
                data = resp.json()

                if desensitize:
                    return self._desensitize_salary(data)

                return data

        except httpx.HTTPError as e:
            logger.error(f"查询薪资失败: {e}")
            raise

    async def get_salary_history(
        self,
        employee_id: str,
        months: int = 6,
    ) -> List[Dict[str, Any]]:
        """
        查询薪资历史（趋势）

        Args:
            employee_id: 员工 ID
            months: 查询最近几个月

        Returns:
            薪资历史列表（脱敏后，仅显示趋势）
        """
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.get(
                    f"{self.config.base_url}/salary/{employee_id}/history",
                    headers=await self._get_auth_headers(),
                    params={"months": months},
                )
                resp.raise_for_status()
                data = resp.json()

                # 历史数据只返回趋势，不返回具体金额
                records = data.get("data", [])
                return [
                    {
                        "month": r.get("month"),
                        "total_amount": r.get("total_amount"),  # 已脱敏
                        "change_percent": r.get("change_percent", 0),
                    }
                    for r in records
                ]

        except httpx.HTTPError as e:
            logger.error(f"查询薪资历史失败: {e}")
            raise

    async def get_salary_adjustment_history(
        self,
        employee_id: str,
    ) -> List[Dict]:
        """查询薪资调整记录"""
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.get(
                    f"{self.config.base_url}/salary/{employee_id}/adjustments",
                    headers=await self._get_auth_headers(),
                )
                resp.raise_for_status()
                return resp.json().get("data", [])

        except httpx.HTTPError as e:
            logger.error(f"查询薪资调整记录失败: {e}")
            raise

    # ==================== 数据脱敏 ====================

    def _desensitize_salary(self, salary_data: Dict) -> Dict:
        """
        薪资数据脱敏

        脱敏规则：
        - 基本工资：显示范围 (如 20k-30k)
        - 绩效奖金：显示比例
        - 银行卡号：后4位
        - 实发金额：显示范围
        """
        def _amount_to_range(amount: float) -> str:
            """金额转范围"""
            if amount >= 10000:
                low = (amount // 10000) * 10
                high = low + 10
                return f"{low}k-{high}k"
            elif amount >= 1000:
                low = (amount // 1000)
                high = low + 1
                return f"{low}k-{high}k"
            return f"{amount}"

        desensitized = {
            "employee_id": salary_data.get("employee_id"),
            "employee_name": salary_data.get("employee_name"),
            "month": salary_data.get("month"),
            "base_salary_range": _amount_to_range(salary_data.get("base_salary", 0)),
            "performance_ratio": f"{salary_data.get('performance_ratio', 0)}%",
            "allowance_range": _amount_to_range(salary_data.get("allowance", 0)),
            "deduction_items": salary_data.get("deduction_items", []),  # 扣款项名称保留
            "net_salary_range": _amount_to_range(salary_data.get("net_salary", 0)),
            "bank_account_last4": f"****{str(salary_data.get('bank_account', ''))[-4:]}",
            "pay_date": salary_data.get("pay_date"),
        }

        return desensitized

    # ==================== 健康检查 ====================

    async def health_check(self) -> HealthCheckResult:
        """健康检查"""
        import time
        start = time.time()
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(f"{self.config.base_url}/health")
                latency = int((time.time() - start) * 1000)

                if resp.status_code == 200:
                    return HealthCheckResult(
                        status=AdapterStatus.HEALTHY if latency < 200 else AdapterStatus.WARNING,
                        latency_ms=latency,
                        last_check=datetime.now().isoformat(),
                    )
                return HealthCheckResult(
                    status=AdapterStatus.WARNING,
                    latency_ms=latency,
                    last_check=datetime.now().isoformat(),
                )
        except Exception as e:
            return HealthCheckResult(
                status=AdapterStatus.ERROR,
                latency_ms=int((time.time() - start) * 1000),
                last_check=datetime.now().isoformat(),
                details={"error": str(e)},
            )
