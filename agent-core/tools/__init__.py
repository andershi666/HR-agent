# -*- coding: utf-8 -*-
"""
HR 工具模块

CrewAI 使用的工具集,封装对 HR 系统的调用.
每个工具对应一个具体的业务操作.
"""

from .employee_tools import QueryEmployeeInfoTool, SearchEmployeesTool
from .attendance_tools import QueryAttendanceTool, GetAttendanceSummaryTool
from .leave_tools import CheckLeaveBalanceTool, SubmitLeaveRequestTool
from .recruitment_tools import SearchCandidatesTool, AnalyzeResumeTool

__all__ = [
    "QueryEmployeeInfoTool",
    "SearchEmployeesTool",
    "QueryAttendanceTool",
    "GetAttendanceSummaryTool",
    "CheckLeaveBalanceTool",
    "SubmitLeaveRequestTool",
    "SearchCandidatesTool",
    "AnalyzeResumeTool",
]
