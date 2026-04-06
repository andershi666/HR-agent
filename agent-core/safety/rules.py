# ============================================
# 安全规则定义
# 定义 AI 操作的安全边界
# ============================================

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class SafetyAction(Enum):
    """安全动作"""
    ALLOW = "allow"                     # 允许执行
    FORBIDDEN = "forbidden"             # 禁止执行（硬拦截）
    CONFIRMATION_REQUIRED = "confirmation_required"  # 需要用户确认


@dataclass
class SafetyRule:
    """安全规则"""
    action_name: str                    # 操作名称
    safety_action: SafetyAction         # 安全动作
    description: str = ""               # 规则描述
    roles: list[str] = field(default_factory=list)  # 适用角色（空=全部）
    conditions: dict = field(default_factory=dict)  # 额外条件
    audit_level: str = "full"           # 审计级别

    def matches_role(self, role: str) -> bool:
        if not self.roles:
            return True
        return role in self.roles


# ============================================
# 预定义安全规则
# ============================================

# AI 完全禁止的操作（硬拦截，所有角色）
FORBIDDEN_RULES = [
    SafetyRule(
        action_name="delete_employee",
        safety_action=SafetyAction.FORBIDDEN,
        description="禁止 AI 删除员工信息",
        audit_level="full",
    ),
    SafetyRule(
        action_name="adjust_salary",
        safety_action=SafetyAction.FORBIDDEN,
        description="禁止 AI 直接调整薪资",
        audit_level="full",
    ),
    SafetyRule(
        action_name="bulk_operations",
        safety_action=SafetyAction.FORBIDDEN,
        description="禁止 AI 执行批量操作",
        audit_level="full",
    ),
    SafetyRule(
        action_name="override_approval",
        safety_action=SafetyAction.FORBIDDEN,
        description="禁止 AI 越权审批",
        audit_level="full",
    ),
    SafetyRule(
        action_name="modify_system_config",
        safety_action=SafetyAction.FORBIDDEN,
        description="禁止 AI 修改系统配置",
        roles=["employee", "hr", "manager"],
        audit_level="full",
    ),
]

# 需要用户确认的操作
CONFIRMATION_RULES = [
    SafetyRule(
        action_name="submit_approval",
        safety_action=SafetyAction.CONFIRMATION_REQUIRED,
        description="提交审批需要用户确认",
        conditions={"prompt_template": "确认提交{type}申请？"},
    ),
    SafetyRule(
        action_name="send_notification",
        safety_action=SafetyAction.CONFIRMATION_REQUIRED,
        description="发送通知需要用户确认",
        conditions={"prompt_template": "确认发送通知给{recipient}？"},
    ),
    SafetyRule(
        action_name="export_data",
        safety_action=SafetyAction.CONFIRMATION_REQUIRED,
        description="导出数据需要用户确认",
        conditions={
            "prompt_template": "确认导出{count}条{type}数据？",
            "max_records": 100,
        },
    ),
    SafetyRule(
        action_name="modify_employee_data",
        safety_action=SafetyAction.CONFIRMATION_REQUIRED,
        description="修改员工数据需要用户确认",
    ),
    SafetyRule(
        action_name="submit_background_check",
        safety_action=SafetyAction.CONFIRMATION_REQUIRED,
        description="发起背调需要用户确认",
        conditions={"prompt_template": "确认对{candidate_name}发起背调？"},
    ),
    SafetyRule(
        action_name="initiate_offboarding",
        safety_action=SafetyAction.CONFIRMATION_REQUIRED,
        description="发起离职流程需要用户确认",
        conditions={"prompt_template": "确认发起{employee_name}的离职流程？"},
    ),
    SafetyRule(
        action_name="prepare_it_accounts",
        safety_action=SafetyAction.CONFIRMATION_REQUIRED,
        description="创建IT账号需要用户确认",
    ),
]


def get_rule_for_action(action_name: str, role: str = "") -> Optional[SafetyRule]:
    """获取操作对应的安全规则"""
    # 优先检查禁止规则
    for rule in FORBIDDEN_RULES:
        if rule.action_name == action_name and rule.matches_role(role):
            return rule

    # 检查确认规则
    for rule in CONFIRMATION_RULES:
        if rule.action_name == action_name and rule.matches_role(role):
            return rule

    return None
