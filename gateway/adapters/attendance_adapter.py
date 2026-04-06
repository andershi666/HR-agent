# -*- coding: utf-8 -*-
"""
考勤系统适配器

对接公司考勤系统，提供：
- 考勤记录查询（打卡时间、迟到、早退）
- 考勤统计（月度汇总）
- 加班记录查询
"""

import logging
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta

import httpx

from .base import (
    BaseSystemAdapter,
    AdapterConfig,
    AdapterStatus,
    QueryFilter,
    HealthCheckResult,
)

logger = logging.getLogger(__name__)


class AttendanceAdapter(BaseSystemAdapter):
    """考勤系统适配器"""

    # 考勤状态映射
    STATUS_MAP = {
        "normal": "正常",
        "late": "迟到",
        "early_leave": "早退",
        "absent": "缺勤",
        "leave": "请假",
        "overtime": "加班",
        "business_trip": "出差",
    }

    def __init__(self, config: Optional[AdapterConfig] = None):
        super().__init__(config or AdapterConfig(
            system_name="考勤系统",
            base_url="http://attendance.hr.local/api/v1",
            timeout=30,
            max_retries=3,
            auth_type="bearer",
            auth_config={"token_url": "http://attendance.hr.local/oauth/token"},
        ))

    async def authenticate(self) -> bool:
        """认证：使用预配置的 API Key"""
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.post(
                    f"{self.config.base_url}/auth/verify",
                    headers={"X-API-Key": self.config.auth_config.get("api_key", "default-key")},
                )
                return resp.status_code == 200
        except Exception as e:
            logger.error(f"考勤系统认证失败: {e}")
            return False

    async def _get_auth_headers(self) -> Dict[str, str]:
        return {
            "X-API-Key": self.config.auth_config.get("api_key", "default-key"),
            "Content-Type": "application/json",
        }

    # ==================== 核心接口 ====================

    async def get_employees(self, filters: QueryFilter) -> List[Dict[str, Any]]:
        """查询员工（考勤系统主要关注考勤数据）"""
        # 缓存检查
        cache_key = f"employees_{filters.page}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached

        # 实际调用考勤系统 API
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.get(
                    f"{self.config.base_url}/employees",
                    headers=await self._get_auth_headers(),
                    params={
                        "page": filters.page,
                        "page_size": filters.page_size,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                employees = data.get("data", [])

                result = self.transform_list(employees)
                self._set_cache(cache_key, result)
                self._log_audit("READ", "employees", {"count": len(result)})

                return result

        except httpx.HTTPError as e:
            logger.error(f"查询员工失败: {e}")
            raise

    async def get_attendance(
        self,
        employee_id: str,
        date_from: str,
        date_to: str,
    ) -> List[Dict]:
        """
        查询考勤记录

        Args:
            employee_id: 员工 ID
            date_from: 开始日期 (YYYY-MM-DD)
            date_to: 结束日期 (YYYY-MM-DD)

        Returns:
            考勤记录列表
        """
        cache_key = f"attendance_{employee_id}_{date_from}_{date_to}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached

        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.get(
                    f"{self.config.base_url}/attendance",
                    headers=await self._get_auth_headers(),
                    params={
                        "employee_id": employee_id,
                        "date_from": date_from,
                        "date_to": date_to,
                    },
                )
                resp.raise_for_status()
                data = resp.json()

                # 转换状态
                records = data.get("data", [])
                for record in records:
                    if "status" in record:
                        status_en = record["status"]
                        record["status_display"] = self.STATUS_MAP.get(status_en, status_en)

                self._set_cache(cache_key, records)
                self._log_audit("READ", f"attendance:{employee_id}", {
                    "date_range": f"{date_from}~{date_to}",
                    "count": len(records),
                })

                return records

        except httpx.HTTPError as e:
            logger.error(f"查询考勤记录失败: {e}")
            raise

    async def get_attendance_summary(
        self,
        employee_id: str,
        month: str,
    ) -> Dict[str, Any]:
        """
        获取月度考勤汇总

        Args:
            employee_id: 员工 ID
            month: 月份 (YYYY-MM)

        Returns:
            月度汇总数据
        """
        cache_key = f"attendance_summary_{employee_id}_{month}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached

        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.get(
                    f"{self.config.base_url}/attendance/summary",
                    headers=await self._get_auth_headers(),
                    params={
                        "employee_id": employee_id,
                        "month": month,
                    },
                )
                resp.raise_for_status()
                data = resp.json()

                result = {
                    "employee_id": employee_id,
                    "month": month,
                    "normal_days": data.get("normal_days", 0),
                    "late_count": data.get("late_count", 0),
                    "early_leave_count": data.get("early_leave_count", 0),
                    "absent_count": data.get("absent_count", 0),
                    "leave_days": data.get("leave_days", 0),
                    "overtime_hours": data.get("overtime_hours", 0),
                    "business_trip_days": data.get("business_trip_days", 0),
                    "work_days": data.get("work_days", 0),
                }

                self._set_cache(cache_key, result)
                return result

        except httpx.HTTPError as e:
            logger.error(f"查询考勤汇总失败: {e}")
            raise

    async def get_overtime_records(
        self,
        employee_id: str,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> List[Dict]:
        """查询加班记录"""
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.get(
                    f"{self.config.base_url}/attendance/overtime",
                    headers=await self._get_auth_headers(),
                    params={
                        "employee_id": employee_id,
                        "date_from": date_from,
                        "date_to": date_to,
                    },
                )
                resp.raise_for_status()
                return resp.json().get("data", [])

        except httpx.HTTPError as e:
            logger.error(f"查询加班记录失败: {e}")
            raise

    # ==================== 健康检查 ====================

    async def health_check(self) -> HealthCheckResult:
        """健康检查"""
        start = datetime.now()
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    f"{self.config.base_url}/health",
                )
                latency = int((datetime.now() - start).total_seconds() * 1000)

                if resp.status_code == 200:
                    return HealthCheckResult(
                        status=AdapterStatus.HEALTHY,
                        latency_ms=latency,
                        last_check=datetime.now().isoformat(),
                    )
                else:
                    return HealthCheckResult(
                        status=AdapterStatus.WARNING,
                        latency_ms=latency,
                        last_check=datetime.now().isoformat(),
                        details={"http_status": resp.status_code},
                    )

        except Exception as e:
            latency = int((datetime.now() - start).total_seconds() * 1000)
            return HealthCheckResult(
                status=AdapterStatus.ERROR,
                latency_ms=latency,
                last_check=datetime.now().isoformat(),
                details={"error": str(e)},
            )

    # ==================== 数据转换 ====================

    def transform_data(self, raw_data: Any) -> Dict[str, Any]:
        """统一考勤数据格式"""
        if not isinstance(raw_data, dict):
            return {"raw_data": raw_data}

        return {
            "employee_id": raw_data.get("emp_id") or raw_data.get("employee_id"),
            "employee_name": raw_data.get("emp_name") or raw_data.get("name"),
            "department": raw_data.get("dept_name") or raw_data.get("department"),
            "work_date": raw_data.get("work_date") or raw_data.get("date"),
            "clock_in": raw_data.get("clock_in_time"),
            "clock_out": raw_data.get("clock_out_time"),
            "status": raw_data.get("status"),
            "status_display": self.STATUS_MAP.get(raw_data.get("status", ""), raw_data.get("status", "")),
            "work_hours": raw_data.get("work_hours", 0),
            "overtime_hours": raw_data.get("overtime_hours", 0),
        }
