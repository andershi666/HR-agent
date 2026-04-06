# ============================================
# 工作流上下文 (Workflow Context)
# 在工作流步骤间传递数据
# ============================================

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class WorkflowContext:
    """工作流执行上下文"""

    workflow_id: str
    workflow_name: str
    session_id: str
    employee_id: str
    role: str = "employee"

    # 执行状态
    status: str = "running"  # running/paused/completed/failed/cancelled
    current_step_id: str = ""
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

    # 步骤间共享数据
    step_results: dict[str, Any] = field(default_factory=dict)
    variables: dict[str, Any] = field(default_factory=dict)

    # 错误信息
    error: Optional[str] = None

    def set_step_result(self, step_id: str, result: Any):
        """设置步骤结果"""
        self.step_results[step_id] = result

    def get_step_result(self, step_id: str) -> Any:
        """获取步骤结果"""
        return self.step_results.get(step_id)

    def set_variable(self, key: str, value: Any):
        """设置变量"""
        self.variables[key] = value

    def get_variable(self, key: str, default: Any = None) -> Any:
        """获取变量"""
        return self.variables.get(key, default)

    def resolve_template(self, template: str) -> str:
        """解析模板变量 {variable_name}"""
        import re
        def replacer(match):
            var_name = match.group(1)
            # 先从 step_results 查找 (step_id.key 格式)
            if "." in var_name:
                step_id, field_name = var_name.split(".", 1)
                result = self.step_results.get(step_id)
                if isinstance(result, dict):
                    return str(result.get(field_name, match.group(0)))
            # 再从 variables 查找
            value = self.variables.get(var_name)
            return str(value) if value is not None else match.group(0)

        return re.sub(r'\{(\w+(?:\.\w+)*)\}', replacer, template)

    def to_dict(self) -> dict[str, Any]:
        return {
            "workflow_id": self.workflow_id,
            "workflow_name": self.workflow_name,
            "session_id": self.session_id,
            "status": self.status,
            "current_step_id": self.current_step_id,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "variables": {
                k: str(v) if not isinstance(v, (str, int, float, bool)) else v
                for k, v in self.variables.items()
            },
            "error": self.error,
        }
