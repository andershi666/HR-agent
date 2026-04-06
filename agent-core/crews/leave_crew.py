# -*- coding: utf-8 -*-
"""
请假审批 Crew

多智能体协作处理请假申请：
1. HR 助手 - 收集请假信息
2. 余额检查员 - 检查假期余额
3. 审批草稿员 - 生成审批单草稿
4. 用户确认 - 强制用户确认后提交

流程：
    用户请求 -> 收集信息 -> 检查余额 -> 生成草稿 -> [用户确认] -> 提交审批
"""

from crewai import Agent, Task, Crew, Process
from typing import Dict, Any, Optional

from safety.middleware import AgentSafetyMiddleware


def create_leave_crew(llm) -> Crew:
    """
    创建请假审批 Crew

    Args:
        llm: LangChain LLM 实例

    Returns:
        Crew 实例
    """
    # ========== 定义智能体 ==========

    info_collector = Agent(
        role="请假信息收集员",
        goal="收集完整的请假申请信息，包括日期、原因、请假类型",
        backstory=(
            "你是一位细心耐心的 HR 助手，擅长引导用户填写请假信息。"
            "你会确认所有必要信息都已收集完整，如有缺失会主动询问。"
        ),
        verbose=True,
        max_iterations=5,
        llm=llm,
    )

    balance_checker = Agent(
        role="假期余额检查员",
        goal="查询员工的假期余额，确认请假天数是否充足",
        backstory=(
            "你负责查询和计算员工的假期余额。"
            "如果余额不足，你会友好地提示并建议替代方案。"
        ),
        verbose=True,
        max_iterations=3,
        llm=llm,
    )

    draft_generator = Agent(
        role="审批单草稿生成员",
        goal="根据收集的信息生成标准格式的请假审批单草稿",
        backstory=(
            "你负责生成规范格式的审批单草稿。"
            "草稿内容需要包含所有必填字段，格式规范，语言正式。"
            "注意：你只生成草稿，不提交审批。提交需要用户确认。"
        ),
        verbose=True,
        max_iterations=3,
        llm=llm,
    )

    # ========== 定义任务 ==========

    collect_info_task = Task(
        description=(
            "收集用户请假申请所需的所有信息：\n"
            "1. 请假类型（年假/事假/病假/婚假/产假等）\n"
            "2. 开始日期\n"
            "3. 结束日期\n"
            "4. 请假原因\n"
            "5. 联系方式（请假期间）\n\n"
            "用户输入: {user_input}\n"
            "如果信息不完整，列出缺失项并请用户补充。"
        ),
        agent=info_collector,
        expected_output="完整的请假申请信息 JSON",
    )

    check_balance_task = Task(
        description=(
            "根据收集到的请假信息，检查员工假期余额：\n"
            "1. 根据请假类型查询对应假期余额\n"
            "2. 计算请假天数\n"
            "3. 判断余额是否充足\n"
            "4. 如不足，提供替代建议\n\n"
            "请假信息: {collect_info_result}"
        ),
        agent=balance_checker,
        expected_output="假期余额检查结果",
    )

    generate_draft_task = Task(
        description=(
            "根据收集信息和余额检查结果，生成请假审批单草稿：\n"
            "格式如下：\n"
            "```\n"
            "请假审批单\n"
            "------------\n"
            "申请人: {姓名}\n"
            "部门: {部门}\n"
            "请假类型: {类型}\n"
            "开始日期: {日期}\n"
            "结束日期: {日期}\n"
            "请假天数: {天数}\n"
            "请假原因: {原因}\n"
            "联系方式: {电话}\n"
            "```\n\n"
            "收集信息: {collect_info_result}\n"
            "余额检查: {check_balance_result}\n\n"
            "重要：在草稿末尾添加提示：'请确认以上信息无误后，回复\"确认\"提交审批。'"
        ),
        agent=draft_generator,
        expected_output="格式化的请假审批单草稿文本",
    )

    # ========== 组装 Crew ==========

    crew = Crew(
        agents=[info_collector, balance_checker, draft_generator],
        tasks=[collect_info_task, check_balance_task, generate_draft_task],
        process=Process.sequential,
        verbose=True,
    )

    return crew
