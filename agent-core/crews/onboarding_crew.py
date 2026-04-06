# -*- coding: utf-8 -*-
"""
入职流程 Crew

多智能体协作处理新员工入职：
1. HR 助手 - 收集员工信息、准备入职材料
2. IT 支持员 - 创建 IT 账号、分配设备
3. 培训协调员 - 安排入职培训
4. 总结员 - 生成入职清单

流程：
    用户请求 -> 收集信息 -> [并行: IT准备 + 培训安排] -> 生成清单
"""

from crewai import Agent, Task, Crew, Process
from typing import Dict, Any


def create_onboarding_crew(llm) -> Crew:
    """创建入职流程 Crew"""

    hr_assistant = Agent(
        role="HR 助理",
        goal="收集新员工信息，准备入职材料清单",
        backstory="你是一位经验丰富的 HR 助理，擅长处理入职流程中的各种事务。",
        verbose=True,
        max_iterations=5,
        llm=llm,
    )

    it_support = Agent(
        role="IT 支持专员",
        goal="为新员工创建 IT 账号、分配办公设备",
        backstory="你是 IT 支持专员，负责新员工的账号开通和设备分配。",
        verbose=True,
        max_iterations=3,
        llm=llm,
    )

    training_coordinator = Agent(
        role="培训协调员",
        goal="安排新员工入职培训计划",
        backstory="你负责制定新员工培训计划，确保新员工快速融入团队。",
        verbose=True,
        max_iterations=3,
        llm=llm,
    )

    summary_agent = Agent(
        role="入职清单生成员",
        goal="汇总所有信息，生成完整的入职清单",
        backstory="你负责汇总各部门的准备情况，生成一份完整的入职清单。",
        verbose=True,
        max_iterations=3,
        llm=llm,
    )

    collect_info_task = Task(
        description=(
            "收集新员工入职所需信息：\n"
            "1. 员工姓名、部门、岗位\n"
            "2. 入职日期\n"
            "3. 紧急联系人\n"
            "4. 特殊需求（如远程办公设备）\n\n"
            "用户输入: {user_input}"
        ),
        agent=hr_assistant,
        expected_output="新员工信息 JSON",
    )

    prepare_it_task = Task(
        description=(
            "根据新员工信息准备 IT 资源：\n"
            "1. 创建企业邮箱账号\n"
            "2. 创建内部系统账号\n"
            "3. 分配办公设备（笔记本/显示器等）\n"
            "4. 配置 VPN 访问\n"
            "5. 安装必要软件\n\n"
            "员工信息: {collect_info_result}"
        ),
        agent=it_support,
        expected_output="IT 准备清单",
    )

    arrange_training_task = Task(
        description=(
            "为新员工安排培训计划：\n"
            "1. 公司文化介绍\n"
            "2. 部门规章制度\n"
            "3. 岗位技能培训\n"
            "4. 导师安排\n\n"
            "员工信息: {collect_info_result}"
        ),
        agent=training_coordinator,
        expected_output="培训计划",
    )

    generate_checklist_task = Task(
        description=(
            "汇总所有信息，生成入职清单：\n\n"
            "员工信息: {collect_info_result}\n"
            "IT 准备: {prepare_it_result}\n"
            "培训安排: {arrange_training_result}\n\n"
            "生成格式化的入职清单，包含各项准备状态。"
        ),
        agent=summary_agent,
        expected_output="完整入职清单",
    )

    return Crew(
        agents=[hr_assistant, it_support, training_coordinator, summary_agent],
        tasks=[collect_info_task, prepare_it_task, arrange_training_task, generate_checklist_task],
        process=Process.sequential,
        verbose=True,
    )
