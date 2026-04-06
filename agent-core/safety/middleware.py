# ============================================
# Agent 安全中间件 (AgentSafetyMiddleware)
# 拦截 AI 的危险操作，强制用户确认
# ============================================

import logging
from dataclasses import dataclass
from typing import Any, Optional

from .rules import (
    SafetyAction,
    SafetyRule,
    get_rule_for_action,
    FORBIDDEN_RULES,
    CONFIRMATION_RULES,
)
from .confirmation_handler import ConfirmationHandler, ConfirmationRequest

logger = logging.getLogger(__name__)


class AgentForbiddenError(Exception):
    """AI 禁止操作异常"""
    def __init__(self, action: str, reason: str = ""):
        self.action = action
        self.reason = reason
        super().__init__(f"AI forbidden action: {action}. {reason}")


@dataclass
class SafetyCheckResult:
    """安全检查结果"""
    action: str
    allowed: bool
    requires_confirmation: bool
    reason: str = ""
    confirmation_request: Optional[ConfirmationRequest] = None


class AgentSafetyMiddleware:
    """
    Agent 安全中间件

    职责:
    1. 在 AI 决策执行工具调用之前进行安全检查
    2. 硬拦截: AI_FORBIDDEN 操作直接抛出异常
    3. 确认拦截: CONFIRMATION_REQUIRED 注入确认节点
    4. 所有敏感操作记录审计日志
    """

    def __init__(
        self,
        confirmation_handler: Optional[ConfirmationHandler] = None,
        custom_forbidden_rules: Optional[list[SafetyRule]] = None,
        custom_confirmation_rules: Optional[list[SafetyRule]] = None,
    ):
        self.confirmation_handler = confirmation_handler or ConfirmationHandler()

        # 合并自定义规则
        self._forbidden_rules = list(FORBIDDEN_RULES)
        if custom_forbidden_rules:
            self._forbidden_rules.extend(custom_forbidden_rules)

        self._confirmation_rules = list(CONFIRMATION_RULES)
        if custom_confirmation_rules:
            self._confirmation_rules.extend(custom_confirmation_rules)

        logger.info(
            f"SafetyMiddleware initialized: "
            f"{len(self._forbidden_rules)} forbidden, "
            f"{len(self._confirmation_rules)} require confirmation"
        )

    async def check(
        self,
        action: str,
        role: str = "employee",
        detail: dict[str, Any] | None = None,
        session_id: str = "",
        employee_id: str = "",
    ) -> SafetyCheckResult:
        """
        检查操作是否安全

        Args:
            action: 操作名称 (如 submit_approval, delete_employee)
            role: 当前用户角色
            detail: 操作详情（用于确认提示模板）
            session_id: 当前会话 ID
            employee_id: 当前员工 ID

        Returns:
            SafetyCheckResult 包含检查结果

        Raises:
            AgentForbiddenError: 操作被硬拦截时抛出
        """
        detail = detail or {}

        # 1. 检查禁止规则
        for rule in self._forbidden_rules:
            if rule.action_name == action and rule.matches_role(role):
                logger.warning(
                    f"Forbidden action intercepted: action={action}, role={role}, "
                    f"employee={employee_id}"
                )
                raise AgentForbiddenError(
                    action=action,
                    reason=rule.description,
                )

        # 2. 检查确认规则
        for rule in self._confirmation_rules:
            if rule.action_name == action and rule.matches_role(role):
                logger.info(
                    f"Confirmation required: action={action}, role={role}, "
                    f"employee={employee_id}"
                )

                # 创建确认请求
                prompt_template = rule.conditions.get(
                    "prompt_template", f"确认执行{action}？"
                )
                confirmation = await self.confirmation_handler.create_request(
                    action=action,
                    detail=detail,
                    prompt_template=prompt_template,
                    session_id=session_id,
                    employee_id=employee_id,
                )

                return SafetyCheckResult(
                    action=action,
                    allowed=False,
                    requires_confirmation=True,
                    reason=rule.description,
                    confirmation_request=confirmation,
                )

        # 3. 允许执行
        return SafetyCheckResult(
            action=action,
            allowed=True,
            requires_confirmation=False,
        )

    async def execute_with_safety(
        self,
        action: str,
        action_func,
        role: str = "employee",
        detail: dict[str, Any] | None = None,
        session_id: str = "",
        employee_id: str = "",
        wait_timeout: float = 120.0,
    ) -> Any:
        """
        带安全检查的操作执行

        如果操作需要确认，会等待用户确认后再执行。
        如果操作被禁止，会抛出 AgentForbiddenError。

        Args:
            action: 操作名称
            action_func: 实际执行的异步函数
            role: 当前用户角色
            detail: 操作详情
            session_id: 会话 ID
            employee_id: 员工 ID
            wait_timeout: 等待用户确认的超时时间

        Returns:
            action_func 的执行结果

        Raises:
            AgentForbiddenError: 操作被禁止
            TimeoutError: 等待确认超时
        """
        # 安全检查
        result = await self.check(
            action=action,
            role=role,
            detail=detail,
            session_id=session_id,
            employee_id=employee_id,
        )

        # 直接允许
        if result.allowed:
            logger.info(f"Action allowed: {action}")
            return await action_func()

        # 需要确认
        if result.requires_confirmation and result.confirmation_request:
            request_id = result.confirmation_request.request_id

            # 返回确认请求（让 SSE 推送给前端）
            # 调用方负责等待确认后再调用 action_func
            return result.confirmation_request

        # 不应到达此处
        raise AgentForbiddenError(action=action, reason="Unknown safety state")

    async def wait_and_execute(
        self,
        request_id: str,
        action_func,
    ) -> Any:
        """
        等待用户确认后执行操作

        Args:
            request_id: 确认请求 ID
            action_func: 确认后执行的函数

        Returns:
            执行结果或 None（用户拒绝/超时）
        """
        status = await self.confirmation_handler.wait_for_confirmation(
            request_id, timeout=120.0
        )

        if status == "confirmed":
            logger.info(f"User confirmed, executing action for request {request_id}")
            return await action_func()
        elif status == "rejected":
            logger.info(f"User rejected action for request {request_id}")
            return None
        else:
            logger.warning(f"Confirmation {status} for request {request_id}")
            return None

    def add_custom_rule(self, rule: SafetyRule):
        """添加自定义安全规则"""
        if rule.safety_action == SafetyAction.FORBIDDEN:
            self._forbidden_rules.append(rule)
        elif rule.safety_action == SafetyAction.CONFIRMATION_REQUIRED:
            self._confirmation_rules.append(rule)
        logger.info(f"Added custom rule: {rule.action_name} -> {rule.safety_action.value}")

    async def health_check(self) -> dict[str, bool]:
        return {
            "middleware": True,
            "confirmation_handler": await self.confirmation_handler.health_check(),
        }
