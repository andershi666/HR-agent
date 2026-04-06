# -*- coding: utf-8 -*-
"""
安全中间件单元测试
"""

import pytest
import asyncio

from agent_core.safety.middleware import AgentSafetyMiddleware, AgentForbiddenError
from agent_core.safety.rules import (
    SafetyRule,
    SafetyAction,
    FORBIDDEN_RULES,
    CONFIRMATION_RULES,
    get_rule_for_action,
)


class TestSafetyRules:
    """安全规则测试"""

    def test_forbidden_rules_exist(self):
        """测试禁止规则列表非空"""
        assert len(FORBIDDEN_RULES) > 0
        action_names = [rule.action_name for rule in FORBIDDEN_RULES]
        assert "delete_employee" in action_names
        assert "adjust_salary" in action_names

    def test_confirmation_rules_exist(self):
        """测试需确认规则列表非空"""
        assert len(CONFIRMATION_RULES) > 0
        action_names = [rule.action_name for rule in CONFIRMATION_RULES]
        assert "submit_approval" in action_names
        assert "export_data" in action_names

    def test_get_rule_for_action_forbidden(self):
        """测试获取禁止规则"""
        rule = get_rule_for_action("delete_employee", "employee")
        assert rule is not None
        assert rule.safety_action == SafetyAction.FORBIDDEN

    def test_get_rule_for_action_confirmation(self):
        """测试获取确认规则"""
        rule = get_rule_for_action("submit_approval", "employee")
        assert rule is not None
        assert rule.safety_action == SafetyAction.CONFIRMATION_REQUIRED

    def test_get_rule_for_action_not_found(self):
        """测试获取不存在的规则"""
        rule = get_rule_for_action("query_attendance", "employee")
        assert rule is None

    def test_safety_rule_matches_role(self):
        """测试规则角色匹配"""
        rule = SafetyRule(
            action_name="test_action",
            safety_action=SafetyAction.FORBIDDEN,
            roles=["admin", "manager"],
        )
        assert rule.matches_role("admin") is True
        assert rule.matches_role("employee") is False

    def test_safety_rule_empty_roles_matches_all(self):
        """测试空角色列表匹配所有"""
        rule = SafetyRule(
            action_name="test_action",
            safety_action=SafetyAction.ALLOW,
            roles=[],
        )
        assert rule.matches_role("any_role") is True


class TestAgentSafetyMiddleware:
    """安全中间件测试"""

    @pytest.fixture
    def middleware(self):
        return AgentSafetyMiddleware()

    @pytest.mark.asyncio
    async def test_forbidden_action_raises_error(self, middleware):
        """测试禁止操作抛出异常"""
        with pytest.raises(AgentForbiddenError):
            await middleware.check(
                action="delete_employee",
                role="employee",
                detail={"employee_id": "001"},
            )

    @pytest.mark.asyncio
    async def test_allowed_action_passes(self, middleware):
        """测试允许操作通过"""
        result = await middleware.check(
            action="query_attendance",
            role="employee",
            detail={"employee_id": "001"},
        )
        assert result.allowed is True
        assert result.requires_confirmation is False

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="需要Redis连接")
    async def test_confirmation_required(self, middleware):
        """测试需确认操作"""
        result = await middleware.check(
            action="submit_approval",
            role="employee",
            detail={"type": "leave"},
        )
        assert result.allowed is False
        assert result.requires_confirmation is True
        assert result.confirmation_request is not None

    @pytest.mark.asyncio
    async def test_add_custom_forbidden_rule(self, middleware):
        """测试添加自定义禁止规则"""
        rule = SafetyRule(
            action_name="custom_action",
            safety_action=SafetyAction.FORBIDDEN,
            roles=["employee"],
        )
        middleware.add_custom_rule(rule)
        
        with pytest.raises(AgentForbiddenError):
            await middleware.check(
                action="custom_action",
                role="employee",
                detail={},
            )

    @pytest.mark.asyncio
    async def test_health_check(self, middleware):
        """测试健康检查"""
        result = await middleware.health_check()
        assert "middleware" in result
        assert result["middleware"] is True
