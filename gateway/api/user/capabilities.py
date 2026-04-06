# -*- coding: utf-8 -*-
"""
动态能力发现 API
"""

from typing import List, Optional
from pydantic import BaseModel

from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPBearer

router = APIRouter()
security = HTTPBearer()


class ToolInfo(BaseModel):
    """工具信息"""
    name: str
    description: str
    parameters: Optional[dict] = None
    requires_confirmation: bool = False
    audit_level: str = "basic"


class AgentInfo(BaseModel):
    """智能体信息"""
    id: str
    name: str
    description: str
    role: str
    tools: List[str]
    example_queries: List[str]
    workflow_name: Optional[str] = None


class WorkflowInfo(BaseModel):
    """工作流信息"""
    name: str
    description: str
    trigger_keywords: List[str]
    agents: List[str]
    requires_confirmation: bool = False


class CapabilitiesResponse(BaseModel):
    """能力发现响应"""
    user_role: str
    agents: List[AgentInfo]
    tools: List[ToolInfo]
    workflows: List[WorkflowInfo]


# 模拟能力数据（实际应从配置动态加载）
_mock_capabilities = {
    "employee": {
        "agents": [
            {
                "id": "general_assistant",
                "name": "HR 助手",
                "description": "通用 HR 问答助手",
                "role": "HR 智能助理",
                "tools": ["query_employee_info", "query_policy"],
                "example_queries": [
                    "年假有多少天",
                    "如何申请加班费",
                    "公司有哪些福利",
                ],
            },
            {
                "id": "leave_assistant",
                "name": "请假助手",
                "description": "请假申请与管理",
                "role": "请假申请专家",
                "tools": ["check_leave_balance", "submit_leave_request"],
                "example_queries": [
                    "我想请年假",
                    "查看我的请假记录",
                ],
                "workflow_name": "leave_approval",
            },
            {
                "id": "attendance_checker",
                "name": "考勤查询",
                "description": "考勤记录查询",
                "role": "考勤专员",
                "tools": ["query_attendance", "export_attendance"],
                "example_queries": [
                    "我这个月考勤怎么样",
                    "上周迟到了几次",
                ],
            },
        ],
        "tools": [
            {
                "name": "query_employee_info",
                "description": "查询员工基本信息",
                "parameters": {"employee_id": "string"},
                "requires_confirmation": False,
            },
            {
                "name": "query_policy",
                "description": "查询公司政策",
                "parameters": {"keyword": "string"},
                "requires_confirmation": False,
            },
            {
                "name": "check_leave_balance",
                "description": "检查假期余额",
                "parameters": {},
                "requires_confirmation": False,
            },
            {
                "name": "submit_leave_request",
                "description": "提交请假申请",
                "parameters": {"start_date": "date", "end_date": "date", "reason": "string"},
                "requires_confirmation": True,
                "audit_level": "high",
            },
        ],
        "workflows": [
            {
                "name": "leave_approval",
                "description": "请假申请审批流程",
                "trigger_keywords": ["请假", "请年假", "请事假", "请假申请"],
                "agents": ["leave_assistant", "balance_checker"],
                "requires_confirmation": True,
            },
        ],
    },
    "hr": {
        "agents": [
            {"id": "recruitment", "name": "招聘专员", "description": "招聘全流程支持", "role": "招聘专家", "tools": ["search_resume", "schedule_interview"], "example_queries": ["帮我搜索前端候选人"]},
            {"id": "onboarding", "name": "入职助手", "description": "新员工入职办理", "role": "入职专家", "tools": ["prepare_onboarding", "send_welcome"], "example_queries": ["小王下周入职"]},
            {"id": "general_assistant", "name": "HR 助手", "description": "通用 HR 问答", "role": "HR 智能助理", "tools": ["*"], "example_queries": ["查下这个月的入职人数"]},
        ],
        "tools": [
            {"name": "search_resume", "description": "搜索简历库", "parameters": {"keywords": "string"}},
            {"name": "schedule_interview", "description": "安排面试", "parameters": {"candidate_id": "string", "time": "datetime"}},
            {"name": "prepare_onboarding", "description": "准备入职材料", "parameters": {"employee_id": "string"}},
        ],
        "workflows": [
            {"name": "recruitment_flow", "description": "招聘流程", "trigger_keywords": ["招聘", "面试", "入职"], "agents": ["recruitment", "interview", "onboarding"]},
            {"name": "employee_onboarding", "description": "入职流程", "trigger_keywords": ["新员工", "入职"], "agents": ["onboarding", "it_support", "training"]},
        ],
    },
    "manager": {
        "agents": [
            {"id": "performance_reviewer", "name": "绩效审查", "description": "团队绩效管理", "role": "绩效管理专家", "tools": ["view_team_performance", "approve_review"], "example_queries": ["看看本季度绩效"]},
            {"id": "team_analytics", "name": "团队分析", "description": "团队数据分析", "role": "数据分析师", "tools": ["team_stats", "trend_analysis"], "example_queries": ["团队离职率如何"]},
        ],
        "tools": [
            {"name": "view_team_performance", "description": "查看团队绩效", "parameters": {"team_id": "string", "period": "string"}},
        ],
        "workflows": [],
    },
}


@router.get("/capabilities", response_model=CapabilitiesResponse)
async def get_capabilities(
    user_role: str = Query(default="employee", description="用户角色"),
    token: str = Depends(security),
):
    """
    获取当前角色可用的能力

    返回该角色可用的：
    - 智能体列表
    - 工具列表
    - 工作流列表
    """
    # 获取能力数据（默认返回 employee 权限）
    capabilities = _mock_capabilities.get(user_role, _mock_capabilities["employee"])

    return CapabilitiesResponse(
        user_role=user_role,
        agents=[AgentInfo(**a) for a in capabilities["agents"]],
        tools=[ToolInfo(**t) for t in capabilities["tools"]],
        workflows=[WorkflowInfo(**w) for w in capabilities["workflows"]],
    )


@router.get("/capabilities/agents")
async def get_agents_by_role(
    user_role: str = Query(description="用户角色"),
    token: str = Depends(security),
):
    """根据角色获取可用的智能体"""
    capabilities = _mock_capabilities.get(user_role, _mock_capabilities["employee"])
    return {"agents": capabilities["agents"]}


@router.get("/capabilities/tools")
async def get_tools_by_role(
    user_role: str = Query(description="用户角色"),
    token: str = Depends(security),
):
    """根据角色获取可用的工具"""
    capabilities = _mock_capabilities.get(user_role, _mock_capabilities["employee"])
    return {"tools": capabilities["tools"]}


@router.get("/capabilities/workflows")
async def get_workflows(
    user_role: str = Query(description="用户角色"),
    token: str = Depends(security),
):
    """获取可用的工作流"""
    capabilities = _mock_capabilities.get(user_role, _mock_capabilities["employee"])
    return {"workflows": capabilities["workflows"]}
