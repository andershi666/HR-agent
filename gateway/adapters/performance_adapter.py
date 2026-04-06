# -*- coding: utf-8 -*-
"""
绩效系统适配器

对接公司绩效系统，提供：
- 绩效查询（个人/团队）
- 考核结果查询
- 目标追踪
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


class PerformanceAdapter(BaseSystemAdapter):
    """绩效系统适配器"""

    def __init__(self, config: Optional[AdapterConfig] = None):
        super().__init__(config or AdapterConfig(
            system_name="绩效系统",
            base_url="http://performance.hr.local/api/v1",
            timeout=30,
            max_retries=3,
            enable_cache=True,
            cache_ttl=300,
            auth_type="bearer",
        ))

    async def authenticate(self) -> bool:
        """认证"""
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.post(
                    f"{self.config.base_url}/auth/verify",
                    headers={"X-API-Key": self.config.auth_config.get("api_key", "perf-key")},
                )
                return resp.status_code == 200
        except Exception as e:
            logger.error(f"绩效系统认证失败: {e}")
            return False

    async def _get_auth_headers(self) -> Dict[str, str]:
        return {
            "X-API-Key": self.config.auth_config.get("api_key", "perf-key"),
            "Content-Type": "application/json",
        }

    async def get_employees(self, filters: QueryFilter) -> List[Dict[str, Any]]:
        """查询员工"""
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

    async def get_performance(
        self,
        employee_id: str,
        period: str = "current",
    ) -> Dict[str, Any]:
        """
        查询绩效信息

        Args:
            employee_id: 员工 ID
            period: 考核周期 (current/q1/q2/q3/q4/annual)

        Returns:
            绩效数据
        """
        self._log_audit("READ", f"performance:{employee_id}", {"period": period})

        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.get(
                    f"{self.config.base_url}/performance/{employee_id}",
                    headers=await self._get_auth_headers(),
                    params={"period": period},
                )
                resp.raise_for_status()
                return resp.json()

        except httpx.HTTPError as e:
            logger.error(f"查询绩效失败: {e}")
            raise

    async def get_team_performance(
        self,
        team_id: str,
        period: str = "current",
    ) -> List[Dict]:
        """查询团队绩效"""
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.get(
                    f"{self.config.base_url}/performance/team/{team_id}",
                    headers=await self._get_auth_headers(),
                    params={"period": period},
                )
                resp.raise_for_status()
                return resp.json().get("data", [])

        except httpx.HTTPError as e:
            logger.error(f"查询团队绩效失败: {e}")
            raise

    async def get_okr_progress(
        self,
        employee_id: str,
    ) -> Dict[str, Any]:
        """查询 OKR 进度"""
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.get(
                    f"{self.config.base_url}/okr/{employee_id}",
                    headers=await self._get_auth_headers(),
                )
                resp.raise_for_status()
                return resp.json()

        except httpx.HTTPError as e:
            logger.error(f"查询 OKR 失败: {e}")
            raise

    async def health_check(self) -> HealthCheckResult:
        """健康检查"""
        import time
        start = time.time()
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(f"{self.config.base_url}/health")
                latency = int((time.time() - start) * 1000)
                status = AdapterStatus.HEALTHY if resp.status_code == 200 else AdapterStatus.WARNING
                return HealthCheckResult(
                    status=status, latency_ms=latency,
                    last_check=datetime.now().isoformat(),
                )
        except Exception as e:
            return HealthCheckResult(
                status=AdapterStatus.ERROR,
                latency_ms=int((time.time() - start) * 1000),
                last_check=datetime.now().isoformat(),
                details={"error": str(e)},
            )
