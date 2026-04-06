# -*- coding: utf-8 -*-
"""
招聘相关工具
"""

from typing import Type, Optional
from pydantic import BaseModel, Field
from crewai.tools import BaseTool


class SearchCandidatesInput(BaseModel):
    keywords: str = Field(description="搜索关键词")
    position: Optional[str] = Field(default=None, description="目标岗位")


class AnalyzeResumeInput(BaseModel):
    candidate_id: str = Field(description="候选人ID")


class SearchCandidatesTool(BaseTool):
    name: str = "search_candidates"
    description: str = "从简历库中搜索匹配的候选人"
    args_schema: Type[BaseModel] = SearchCandidatesInput

    def _run(self, keywords: str, position: Optional[str] = None) -> str:
        return (
            f"搜索关键词: {keywords}, 岗位: {position or '不限'}\n"
            f"找到 15 位匹配候选人:\n"
            f"1. 王五 - 5年经验 - 匹配度 95%\n"
            f"2. 赵六 - 3年经验 - 匹配度 88%\n"
            f"3. 钱七 - 7年经验 - 匹配度 82%"
        )


class AnalyzeResumeTool(BaseTool):
    name: str = "analyze_resume"
    description: str = "分析候选人简历"
    args_schema: Type[BaseModel] = AnalyzeResumeInput

    def _run(self, candidate_id: str) -> str:
        return (
            f"候选人 {candidate_id} 简历分析:\n"
            f"- 姓名: 王五\n"
            f"- 学历: 本科 - 计算机科学\n"
            f"- 工作经验: 5年\n"
            f"- 核心技能: Python, Java, React\n"
            f"- 项目经验: 3个大型项目\n"
            f"- 综合评估: 优秀"
        )
