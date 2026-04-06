# -*- coding: utf-8 -*-
"""
员工信息查询工具
"""

from typing import Type, Optional
from pydantic import BaseModel, Field
from crewai.tools import BaseTool


class QueryEmployeeInfoInput(BaseModel):
    employee_id: str = Field(description="员工ID")


class SearchEmployeesInput(BaseModel):
    keyword: str = Field(description="搜索关键词")
    department: Optional[str] = Field(default=None, description="部门筛选")


class QueryEmployeeInfoTool(BaseTool):
    name: str = "query_employee_info"
    description: str = "根据员工ID查询员工的基本信息"
    args_schema: Type[BaseModel] = QueryEmployeeInfoInput

    def _run(self, employee_id: str) -> str:
        mock_data = {
            "EMP001": {"name": "张三", "department": "技术部", "position": "高级工程师", "join_date": "2020-03-15"},
            "EMP002": {"name": "李四", "department": "产品部", "position": "产品经理", "join_date": "2021-07-01"},
        }
        data = mock_data.get(employee_id, {"name": "未知", "department": "未知", "position": "未知", "join_date": "N/A"})
        return f"员工信息: 姓名={data['name']}, 部门={data['department']}, 岗位={data['position']}, 入职日期={data['join_date']}"


class SearchEmployeesTool(BaseTool):
    name: str = "search_employees"
    description: str = "根据关键词搜索员工"
    args_schema: Type[BaseModel] = SearchEmployeesInput

    def _run(self, keyword: str, department: Optional[str] = None) -> str:
        return f"搜索关键词: {keyword}, 部门: {department or '全部'}. 找到 5 条匹配结果."
