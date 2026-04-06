# -*- coding: utf-8 -*-
"""
考勤查询工具
"""

from typing import Type, Optional
from pydantic import BaseModel, Field
from crewai.tools import BaseTool


class QueryAttendanceInput(BaseModel):
    employee_id: str = Field(description="员工ID")
    month: str = Field(description="查询月份 (YYYY-MM)")


class GetAttendanceSummaryInput(BaseModel):
    employee_id: str = Field(description="员工ID")
    month: str = Field(description="查询月份 (YYYY-MM)")


class QueryAttendanceTool(BaseTool):
    name: str = "query_attendance"
    description: str = "查询指定员工某月的考勤记录明细"
    args_schema: Type[BaseModel] = QueryAttendanceInput

    def _run(self, employee_id: str, month: str) -> str:
        return (
            f"员工 {employee_id} {month} 考勤记录:\n"
            f"- 正常出勤: 20 天\n"
            f"- 请假: 2 天\n"
            f"- 迟到: 0 次\n"
            f"- 早退: 0 次\n"
            f"- 加班: 12 小时"
        )


class GetAttendanceSummaryTool(BaseTool):
    name: str = "get_attendance_summary"
    description: str = "获取员工某月的考勤汇总统计"
    args_schema: Type[BaseModel] = GetAttendanceSummaryInput

    def _run(self, employee_id: str, month: str) -> str:
        return (
            f"员工 {employee_id} {month} 考勤汇总:\n"
            f"- 应出勤天数: 22天\n"
            f"- 实际出勤: 20天\n"
            f"- 请假: 2天\n"
            f"- 迟到: 0次\n"
            f"- 加班: 12小时\n"
            f"- 出勤率: 90.9%"
        )
