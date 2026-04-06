# ============================================
# 工作流引擎 (Workflow Engine)
# YAML 驱动的多步骤编排引擎
# ============================================

import logging
from pathlib import Path
from typing import Any, Optional

import yaml

from .context import WorkflowContext
from .executor import StepExecutor

logger = logging.getLogger(__name__)


class WorkflowEngine:
    """
    工作流引擎

    - 从 YAML 配置加载工作流定义
    - 根据触发词匹配工作流
    - 按步骤顺序执行（支持并行和条件分支）
    - 与安全中间件集成（确认节点注入）
    """

    def __init__(
        self,
        config_path: str = "agent-core/config/workflows.yaml",
        step_executor: Optional[StepExecutor] = None,
    ):
        self.config_path = config_path
        self.step_executor = step_executor or StepExecutor()
        self._workflows: dict[str, dict] = {}

    async def load(self):
        """从 YAML 加载工作流定义"""
        path = Path(self.config_path)
        if not path.exists():
            logger.warning(f"Workflow config not found: {self.config_path}")
            return

        with open(path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        self._workflows = config.get("workflows", {})
        logger.info(f"Loaded {len(self._workflows)} workflows")

    async def match(self, user_input: str) -> Optional[str]:
        """
        根据用户输入匹配工作流

        Args:
            user_input: 用户输入文本

        Returns:
            匹配到的工作流 ID，未匹配返回 None
        """
        for wf_id, wf_config in self._workflows.items():
            keywords = wf_config.get("trigger_keywords", [])
            for kw in keywords:
                if kw in user_input:
                    logger.info(f"Matched workflow '{wf_id}' for input: {user_input[:50]}")
                    return wf_id
        return None

    async def execute(
        self,
        workflow_id: str,
        context: WorkflowContext,
    ) -> WorkflowContext:
        """
        执行工作流

        Args:
            workflow_id: 工作流 ID
            context: 工作流上下文

        Returns:
            更新后的工作流上下文
        """
        wf_config = self._workflows.get(workflow_id)
        if not wf_config:
            context.error = f"Workflow not found: {workflow_id}"
            context.status = "failed"
            return context

        steps = wf_config.get("steps", [])
        logger.info(f"Executing workflow '{workflow_id}' with {len(steps)} steps")

        # 构建步骤索引和依赖图
        step_map = {s["id"]: s for s in steps}
        executed_steps = set()

        for step in steps:
            step_id = step["id"]

            # 检查依赖是否满足
            depends_on = step.get("depends_on", [])
            if not all(d in executed_steps for d in depends_on):
                continue

            try:
                # 执行步骤
                result = await self.step_executor.execute(step, context)
                context.set_step_result(step_id, result)
                context.current_step_id = step_id
                executed_steps.add(step_id)

                # 处理条件分支
                if step.get("type") == "action" and step.get("action") == "conditional_branch":
                    branch = self._evaluate_condition(step, context)
                    if branch:
                        next_step_id = step["branches"].get(branch)
                        if next_step_id and next_step_id in step_map:
                            next_result = await self.step_executor.execute(
                                step_map[next_step_id], context
                            )
                            context.set_step_result(next_step_id, next_result)
                            executed_steps.add(next_step_id)

                # 终端步骤检查
                if step.get("is_terminal", False):
                    logger.info(f"Workflow '{workflow_id}' reached terminal step: {step_id}")
                    context.status = "completed"
                    break

                # 需要用户确认的步骤
                if step.get("type") == "action" and step.get("action") == "user_confirmation":
                    context.status = "awaiting_confirmation"
                    logger.info(f"Workflow '{workflow_id}' awaiting confirmation at step: {step_id}")
                    break

            except Exception as e:
                logger.error(f"Step {step_id} failed: {e}")
                context.error = f"Step {step_id} failed: {str(e)}"
                context.status = "failed"
                break

        return context

    async def resume(
        self,
        workflow_id: str,
        context: WorkflowContext,
        confirmation_result: str = "confirmed",
    ) -> WorkflowContext:
        """
        恢复被暂停的工作流（用户确认后）

        Args:
            workflow_id: 工作流 ID
            context: 当前上下文
            confirmation_result: 确认结果 (confirmed/rejected)
        """
        if confirmation_result == "rejected":
            context.status = "cancelled"
            return context

        # 找到暂停的步骤，继续执行后续步骤
        paused_step_id = context.current_step_id
        wf_config = self._workflows.get(workflow_id)
        if not wf_config:
            return context

        steps = wf_config.get("steps", [])
        found_paused = False

        for step in steps:
            if step["id"] == paused_step_id:
                found_paused = True
                continue

            if not found_paused:
                continue

            try:
                result = await self.step_executor.execute(step, context)
                context.set_step_result(step["id"], result)
                context.current_step_id = step["id"]

                if step.get("is_terminal", False):
                    context.status = "completed"
                    break
            except Exception as e:
                context.error = str(e)
                context.status = "failed"
                break

        return context

    def _evaluate_condition(self, step: dict, context: WorkflowContext) -> str | None:
        """评估条件表达式"""
        condition = step.get("condition", "")
        # 简单的模板变量解析
        resolved = context.resolve_template(condition)

        try:
            return "true" if eval(resolved) else "false"  # noqa: S307
        except Exception:
            return None

    def list_workflows(self) -> list[dict[str, Any]]:
        """列出所有工作流"""
        return [
            {
                "id": wf_id,
                "name": wf.get("name", wf_id),
                "description": wf.get("description", ""),
                "trigger_keywords": wf.get("trigger_keywords", []),
                "steps_count": len(wf.get("steps", [])),
                "timeout": wf.get("timeout", 300),
                "required_roles": wf.get("required_roles", []),
            }
            for wf_id, wf in self._workflows.items()
        ]
