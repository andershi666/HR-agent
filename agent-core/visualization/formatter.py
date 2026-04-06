# ============================================
# 事件格式化输出
# 将 SSE 事件转换为前端可渲染的格式
# ============================================

from typing import Any

from .event_types import EventType, ToolEvent, ConfirmationEvent


class EventFormatter:
    """
    事件格式化器

    将后端 SSE 事件转换为前端可渲染的 JSON 格式。
    前端根据 event type 渲染不同 UI 组件。
    """

    # 前端渲染类型映射
    RENDER_TYPES = {
        EventType.TOOL_START: "thinking",
        EventType.TOOL_PROGRESS: "progress",
        EventType.TOOL_COMPLETE: "result_card",
        EventType.TOOL_ERROR: "error_card",
        EventType.CONFIRMATION_REQUEST: "confirm_dialog",
        EventType.CONFIRMATION_RESULT: "confirm_result",
        EventType.WORKFLOW_START: "workflow_start",
        EventType.WORKFLOW_STEP_START: "step_indicator",
        EventType.WORKFLOW_STEP_COMPLETE: "step_complete",
        EventType.WORKFLOW_COMPLETE: "workflow_complete",
        EventType.WORKFLOW_ERROR: "workflow_error",
        EventType.SYSTEM_MESSAGE: "system_message",
        EventType.ERROR: "error_alert",
    }

    @classmethod
    def format(cls, event_data: dict[str, Any]) -> dict[str, Any]:
        """
        格式化事件为前端渲染格式

        Args:
            event_data: 原始事件数据

        Returns:
            前端渲染所需的 JSON 格式
        """
        event_type = event_data.get("event", "")

        try:
            evt = EventType(event_type)
            render_type = cls.RENDER_TYPES.get(evt, "unknown")
        except ValueError:
            render_type = "unknown"

        formatted = {
            "renderType": render_type,
            "event": event_type,
            "timestamp": event_data.get("timestamp", ""),
            "sessionId": event_data.get("session_id", ""),
        }

        # 根据事件类型添加特定字段
        if evt in (
            EventType.TOOL_START,
            EventType.TOOL_PROGRESS,
            EventType.TOOL_COMPLETE,
            EventType.TOOL_ERROR,
        ):
            formatted.update({
                "toolName": event_data.get("tool_name", ""),
                "description": event_data.get("description", ""),
                "progress": event_data.get("progress", 0),
                "resultSummary": event_data.get("result_summary", ""),
                "errorMessage": event_data.get("error_message", ""),
                "suggestion": event_data.get("suggestion", ""),
            })

        elif evt == EventType.CONFIRMATION_REQUEST:
            formatted.update({
                "requestId": event_data.get("request_id", ""),
                "action": event_data.get("action", ""),
                "prompt": event_data.get("prompt", ""),
                "expiresAt": event_data.get("expires_at", ""),
                "detail": event_data.get("detail", {}),
            })

        return formatted

    @classmethod
    def format_for_lobe_chat(cls, event_data: dict[str, Any]) -> str:
        """
        格式化为 LobeChat 可识别的格式

        LobeChat 支持在流式输出中嵌入结构化数据。
        使用特殊的标记格式让 LobeChat 解析并渲染。
        """
        formatted = cls.format(event_data)
        render_type = formatted["renderType"]

        if render_type == "thinking":
            return f"🔍 **{formatted['toolName']}**: {formatted['description']}\n\n"
        elif render_type == "progress":
            return f"⏳ {formatted['toolName']} 进度: {formatted['progress']}% {formatted.get('description', '')}\n\n"
        elif render_type == "result_card":
            return f"✅ {formatted['toolName']} 完成\n{formatted['resultSummary']}\n\n"
        elif render_type == "error_card":
            return f"❌ {formatted['toolName']} 错误: {formatted['errorMessage']}\n💡 建议: {formatted['suggestion']}\n\n"
        elif render_type == "confirm_dialog":
            return f"⚠️ **需要确认**: {formatted['prompt']}\n\n"
        else:
            return str(event_data)
