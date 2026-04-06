# -*- coding: utf-8 -*-
"""
请假相关工具
"""

from typing import Type
from pydantic import BaseModel, Field
from crewai.tools import BaseTool


class CheckLeaveBalanceInput(BaseModel):
    employee_id: str = Field(description="员工ID")


class SubmitLeaveRequestInput(BaseModel):
    employee_id: str = Field(description="员工ID")
    leave_type: str = Field(description="请假类型")
    start_date: str = Field(description="开始日期 (YYYY-MM-DD)")
    end_date: str = Field(description="结束日期 (YYYY-MM-DD)")
    reason: str = Field(description="请假原因")


class CheckLeaveBalanceTool(BaseTool):
    name: str = "check_leave_balance"
    description: str = "查询员工的各类假期余额"
    args_schema: Type[BaseModel] = CheckLeaveBalanceInput

    def _run(self, employee_id: str) -> str:
        return (
            f"员工 {employee_id} 假期余额:\n"
            f"- 年假: 5/10 天\n"
            f"- 事假: 3/5 天\n"
            f"- 病假: 0/15 天\n"
            f"- 婚假: 10/10 天\n"
            f"- 产假: 0/188 天"
        )


class SubmitLeaveRequestTool(BaseTool):
    name: str = "submit_leave_request"
    description: str = "提交请假申请到审批系统"
    args_schema: Type[BaseModel] = SubmitLeaveRequestInput

    requires_confirmation: bool = True

    def _run(self, employee_id: str, leave_type: str, start_date: str, end_date: str, reason: str) -> str:
        return (
            f"请假审批草稿已生成:\n"
            f"- 员工: {employee_id}\n"
            f"- 类型: {leave_type}\n"
            f"- 日期: {start_date} 至 {end_date}\n"
            f"- 原因: {reason}\n\n"
            f"请确认后回复'确认'提交审批。"
        )
