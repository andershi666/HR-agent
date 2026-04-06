# -*- coding: utf-8 -*-
"""
招聘流程 Crew

多智能体协作处理招聘：
1. 需求分析师 - 分析招聘需求
2. 简历筛选员 - 搜索和筛选候选人
3. 面试安排员 - 安排面试日程
4. 评估员 - 汇总候选人评估

流程：
    招聘需求 -> 搜索候选人 -> 筛选评估 -> 安排面试
"""

from crewai import Agent, Task, Crew, Process


def create_recruitment_crew(llm) -> Crew:
    """创建招聘流程 Crew"""

    requirement_analyst = Agent(
        role="招聘需求分析师",
        goal="分析招聘需求，明确岗位要求和筛选标准",
        backstory="你是招聘需求分析师，擅长将模糊的招聘需求转化为明确的岗位要求和筛选标准。",
        verbose=True,
        max_iterations=3,
        llm=llm,
    )

    resume_screener = Agent(
        role="简历筛选员",
        goal="根据岗位要求搜索和筛选候选人简历",
        backstory="你是简历筛选专家，能快速从大量简历中识别出符合要求的候选人。",
        verbose=True,
        max_iterations=5,
        llm=llm,
    )

    interview_scheduler = Agent(
        role="面试安排员",
        goal="协调面试官和候选人时间，安排面试日程",
        backstory="你负责面试日程安排，确保面试流程顺畅。",
        verbose=True,
        max_iterations=3,
        llm=llm,
    )

    analyze_requirement_task = Task(
        description=(
            "分析招聘需求，提取关键信息：\n"
            "1. 岗位名称和级别\n"
            "2. 技能要求（必须/加分）\n"
            "3. 经验要求\n"
            "4. 薪资范围\n"
            "5. 其他特殊要求\n\n"
            "用户输入: {user_input}"
        ),
        agent=requirement_analyst,
        expected_output="结构化的岗位要求 JSON",
    )

    screen_resumes_task = Task(
        description=(
            "根据岗位要求搜索和筛选候选人：\n"
            "1. 搜索匹配的候选人\n"
            "2. 按匹配度排序\n"
            "3. 筛选 Top 10 候选人\n"
            "4. 生成候选人简评\n\n"
            "岗位要求: {analyze_requirement_result}"
        ),
        agent=resume_screener,
        expected_output="候选人列表和简评",
    )

    schedule_interview_task = Task(
        description=(
            "根据候选人列表安排面试：\n"
            "1. 为每个候选人分配面试官\n"
            "2. 确定面试时间和形式\n"
            "3. 生成面试日程表\n"
            "4. 发送面试邀请\n\n"
            "候选人列表: {screen_resumes_result}"
        ),
        agent=interview_scheduler,
        expected_output="面试日程安排",
    )

    return Crew(
        agents=[requirement_analyst, resume_screener, interview_scheduler],
        tasks=[analyze_requirement_task, screen_resumes_task, schedule_interview_task],
        process=Process.sequential,
        verbose=True,
    )
