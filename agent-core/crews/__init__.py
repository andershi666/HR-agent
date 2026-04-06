# -*- coding: utf-8 -*-
"""
Crew 定义模块

基于 CrewAI 的多智能体协作流程定义。
每个场景对应一个 Crew，包含多个 Agent 和 Task。
"""

from .leave_crew import create_leave_crew
from .onboarding_crew import create_onboarding_crew
from .recruitment_crew import create_recruitment_crew

__all__ = [
    "create_leave_crew",
    "create_onboarding_crew",
    "create_recruitment_crew",
]
