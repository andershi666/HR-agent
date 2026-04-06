# ============================================
# SSE 事件类型定义
# ============================================

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class EventType(Enum):
    """事件类型枚举"""
    # 工具执行事件
    TOOL_START = "tool_start"
    TOOL_PROGRESS = "tool_progress"
    TOOL_COMPLETE = "tool_complete"
    TOOL_ERROR = "tool_error"

    # 确认事件
    CONFIRMATION_REQUEST = "confirmation_request"
    CONFIRMATION_RESULT = "confirmation_result"

    # 工作流事件
    WORKFLOW_START = "workflow_start"
    WORKFLOW_STEP_START = "workflow_step_start"
    WORKFLOW_STEP_COMPLETE = "workflow_step_complete"
    WORKFLOW_COMPLETE = "workflow_complete"
    WORKFLOW_ERROR = "workflow_error"

    # 系统事件
    SYSTEM_MESSAGE = "system_message"
    ERROR = "error"


@dataclass
class ToolEvent:
    """工具执行事件"""
    event_type: EventType
    tool_name: str
    session_id: str
    timestamp: datetime = field(default_factory=datetime.now)
    # 各阶段特有字段
    description: str = ""
    progress: int = 0                # 0-100
    step_description: str = ""
    result_summary: str = ""
    error_message: str = ""
    suggestion: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        base = {
            "event": self.event_type.value,
            "tool_name": self.tool_name,
            "session_id": self.session_id,
            "timestamp": self.timestamp.isoformat(),
        }
        if self.event_type == EventType.TOOL_START:
            base["description"] = self.description
        elif self.event_type == EventType.TOOL_PROGRESS:
            base["progress"] = self.progress
            base["step_description"] = self.step_description
        elif self.event_type == EventType.TOOL_COMPLETE:
            base["result_summary"] = self.result_summary
        elif self.event_type == EventType.TOOL_ERROR:
            base["error_message"] = self.error_message
            base["suggestion"] = self.suggestion
        return base


@dataclass
class ConfirmationEvent:
    """确认请求事件"""
    event_type: EventType
    request_id: str
    action: str
    prompt: str
    session_id: str
    timestamp: datetime = field(default_factory=datetime.now)
    detail: dict[str, Any] = field(default_factory=dict)
    expires_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "event": self.event_type.value,
            "request_id": self.request_id,
            "action": self.action,
            "prompt": self.prompt,
            "session_id": self.session_id,
            "timestamp": self.timestamp.isoformat(),
            "expires_at": self.expires_at,
            "detail": self.detail,
        }
