# ============================================
# 步骤执行器 (Step Executor)
# 执行工作流中的单个步骤
# ============================================

import logging
from typing import Any

from .context import WorkflowContext

logger = logging.getLogger(__name__)


class StepExecutor:
    """
    工作流步骤执行器

    支持的步骤类型:
    - agent: 调用智能体
    - tool: 直接调用工具
    - action: 执行特殊动作（条件分支/用户确认/数据校验）
    - parallel: 并行执行多个子步骤
    """

    async def execute(self, step: dict, context: WorkflowContext) -> Any:
        """执行单个步骤"""
        step_type = step.get("type", "")
        step_name = step.get("name", step.get("id", "unknown"))

        logger.info(f"Executing step: {step_name} (type={step_type})")

        try:
            if step_type == "agent":
                return await self._execute_agent(step, context)
            elif step_type == "tool":
                return await self._execute_tool(step, context)
            elif step_type == "action":
                return await self._execute_action(step, context)
            elif step_type == "parallel":
                return await self._execute_parallel(step, context)
            else:
                logger.warning(f"Unknown step type: {step_type}")
                return None
        except Exception as e:
            logger.error(f"Step {step_name} failed: {e}")
            raise

    async def _execute_agent(self, step: dict, context: WorkflowContext) -> Any:
        """执行智能体步骤"""
        agent_id = step.get("agent", "")
        tools = step.get("tools", [])
        prompt = step.get("agent_prompt", step.get("description", ""))

        # 解析模板变量
        prompt = context.resolve_template(prompt)

        logger.info(f"Agent step: agent={agent_id}, tools={tools}")

        # TODO: 实际调用 CrewAI Agent
        # result = await crew.run(agent_id, prompt, tools)
        result = {
            "agent": agent_id,
            "prompt": prompt,
            "status": "executed",
            # "output": result,
        }

        return result

    async def _execute_tool(self, step: dict, context: WorkflowContext) -> Any:
        """执行工具步骤"""
        tool_name = step.get("tool", "")
        tool_params = step.get("parameters", {})
        step_description = step.get("description", "")

        # 从上下文解析参数
        resolved_params = {}
        for key, value in tool_params.items():
            if isinstance(value, str):
                resolved_params[key] = context.resolve_template(value)
            else:
                resolved_params[key] = value

        logger.info(f"Tool step: tool={tool_name}, params={list(resolved_params.keys())}")

        # TODO: 实际调用工具
        # result = await tool_registry.call(tool_name, **resolved_params)
        result = {
            "tool": tool_name,
            "status": "executed",
            "description": step_description,
        }

        return result

    async def _execute_action(self, step: dict, context: WorkflowContext) -> Any:
        """执行特殊动作"""
        action = step.get("action", "")

        if action == "user_confirmation":
            return await self._handle_confirmation(step, context)
        elif action == "conditional_branch":
            return {"evaluated": True, "action": action}
        elif action == "data_validation":
            return await self._handle_validation(step, context)
        elif action == "identity_verify":
            return {"verified": True, "action": action}
        else:
            logger.warning(f"Unknown action: {action}")
            return {"action": action, "status": "skipped"}

    async def _handle_confirmation(self, step: dict, context: WorkflowContext) -> Any:
        """处理用户确认动作"""
        prompt = step.get("confirmation_prompt", "请确认操作？")
        prompt = context.resolve_template(prompt)

        logger.info(f"Confirmation step: {prompt[:50]}...")

        # 确认请求将通过安全中间件创建
        # 这里只标记需要确认
        return {
            "requires_confirmation": True,
            "prompt": prompt,
            "step_id": step.get("id", ""),
        }

    async def _handle_validation(self, step: dict, context: WorkflowContext) -> Any:
        """处理数据校验"""
        rules = step.get("validation_rules", [])
        errors = []

        for rule in rules:
            field_name = rule.get("field", "")
            rule_type = rule.get("rule", "required")

            value = context.get_variable(field_name)
            if rule_type == "required" and not value:
                errors.append(f"{field_name} 不能为空")
            elif rule_type.startswith("regex:") and value:
                import re
                pattern = rule_type.split(":", 1)[1]
                if not re.match(pattern, str(value)):
                    errors.append(f"{field_name} 格式不正确")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
        }

    async def _execute_parallel(self, step: dict, context: WorkflowContext) -> Any:
        """并行执行多个子步骤"""
        import asyncio

        parallel_step_ids = step.get("parallel_steps", [])
        logger.info(f"Parallel step: {parallel_step_ids}")

        # 子步骤需要从工作流配置中获取
        # 这里返回并行标记，实际执行由 WorkflowEngine 处理
        return {
            "parallel": True,
            "steps": parallel_step_ids,
            "status": "scheduled",
        }
