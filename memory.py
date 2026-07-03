"""
对话记忆管理 — 支持多轮上下文的持久化存储
"""
import json
from datetime import datetime
from typing import List


class ConversationMemory:
    """文件级会话记忆，每次对话持久化存储"""

    def __init__(self, max_turns: int = 20):
        self.max_turns = max_turns
        self.messages: List[dict] = []
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    def add_user_message(self, content: str):
        self.messages.append({"role": "user", "content": content})
        self._trim()

    def add_assistant_message(self, content: str):
        self.messages.append({"role": "assistant", "content": content})
        self._trim()

    def add_tool_result(self, tool_name: str, content: str):
        """记录工具调用的结果"""
        self.messages.append({
            "role": "tool",
            "name": tool_name,
            "content": content
        })
        self._trim()

    def add_system_message(self, content: str):
        self.messages.append({"role": "system", "content": content})

    def get_context(self, system_prompt: str = "") -> List[dict]:
        """获取完整的消息上下文（含system prompt）"""
        ctx = []
        if system_prompt:
            ctx.append({"role": "system", "content": system_prompt})
        ctx.extend(self.messages[-self.max_turns * 2:])  # 保留最近的轮次
        return ctx

    def _trim(self):
        """限制消息总数，防止上下文过长"""
        if len(self.messages) > self.max_turns * 2 + 5:  # 留一些system和tool消息空间
            self.messages = self.messages[-(self.max_turns * 2):]

    def clear(self):
        self.messages = []

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "message_count": len(self.messages),
            "messages": self.messages
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
