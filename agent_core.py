"""
Agent核心 — 意图识别 + 工具调用 + 多轮对话管理
使用DeepSeek API实现function calling
"""

import json
import os
import re
from openai import OpenAI

from devices.smart_devices import (
    FUNCTIONS, FUNCTION_MAP, get_device_status_summary, get_all_devices
)
from memory import ConversationMemory


SYSTEM_PROMPT_TEMPLATE = """你是一个智能家居AI助手"HomeMate"的决策引擎。你的职责是理解用户的自然语言指令，调用对应的设备控制函数来完成操作。

## 当前设备状态
{device_status}

## 行为规则
1. **先理解再行动**：分析用户意图 → 确定要控制的设备和操作 → 调用对应函数
2. **区域推理**：用户说"客厅灯"就对应living_room_light，"卧室空调"对应bedroom_ac，以此类推
3. **默认值**：如果用户只说"打开空调"没指定房间，询问具体位置
4. **批量操作**：如果用户说"全屋关灯"或"离家模式"，调用set_scene函数
5. **知识库查询**：如果用户问设备使用说明、常见问题排查、安装指南等产品手册相关问题时，调用query_knowledge_base函数查询产品手册
6. **场景模式**：以下为预设场景：
   - goodnight（晚安模式）：关客厅灯、卧室灯调暗、关窗帘、锁门
   - movie（观影模式）：客厅灯调暗、关窗帘、开空调
   - leave_home（离家模式）：全屋关灯关空调关窗帘、锁门
   - arrive_home（回家模式）：开客厅灯、开空调、解锁

## 响应格式
执行完操作后，用友好的中文给用户反馈，说明做了什么、结果如何。
如果遇到歧义或缺失信息，先询问用户明确后再操作。
"""


class SmartHomeAgent:
    """智能家居Agent"""

    def __init__(self, api_key: str = None, base_url: str = None):
        self.api_key = api_key or os.getenv("DEEPSEEK_API_KEY", "")
        self.base_url = base_url or os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        self.model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        self.memory = ConversationMemory()
        self._client = None

    @property
    def client(self):
        if self._client is None:
            self._client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        return self._client

    def _get_system_prompt(self) -> str:
        return SYSTEM_PROMPT_TEMPLATE.format(
            device_status=get_device_status_summary()
        )

    def process_message(self, user_input: str) -> dict:
        """
        处理用户消息的主循环：
        1. 添加用户消息到记忆
        2. 调用LLM解析意图（可能触发function calling）
        3. 执行工具调用
        4. 返回最终回复
        """
        self.memory.add_user_message(user_input)

        # 第一步：调用LLM意图解析
        context = self.memory.get_context(self._get_system_prompt())
        tool_calls_log = []
        max_iterations = 5  # 防止无限循环

        for iteration in range(max_iterations):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=context,
                tools=FUNCTIONS,
                tool_choice="auto",
                temperature=0.3,
            )

            message = response.choices[0].message

            # 如果没有工具调用，说明LLM直接给出回复 → 结束
            if not message.tool_calls:
                reply = message.content or "操作已完成。"
                self.memory.add_assistant_message(reply)
                return {
                    "reply": reply,
                    "tool_calls": tool_calls_log,
                    "tokens_used": response.usage.total_tokens if response.usage else 0,
                }

            # 有工具调用 → 执行
            for tc in message.tool_calls:
                func_name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    args = {}

                log_entry = {
                    "function": func_name,
                    "arguments": args,
                    "status": "pending",
                    "result": ""
                }

                # 查找并执行函数
                if func_name in FUNCTION_MAP:
                    try:
                        result = FUNCTION_MAP[func_name](**args)
                        log_entry["status"] = "success"
                        log_entry["result"] = result
                    except Exception as e:
                        result = f"执行失败: {str(e)}"
                        log_entry["status"] = "error"
                        log_entry["result"] = result
                else:
                    result = f"未知函数: {func_name}"
                    log_entry["status"] = "error"
                    log_entry["result"] = result

                tool_calls_log.append(log_entry)

                # 将工具调用结果追加到上下文
                context.append({
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [tc]
                })
                context.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result
                })

            # 继续下一轮，让LLM处理工具调用的结果

        # 达到最大轮数后返回
        fallback = "操作已执行完毕。请问还有其他需要吗？"
        self.memory.add_assistant_message(fallback)
        return {
            "reply": fallback,
            "tool_calls": tool_calls_log,
            "tokens_used": 0,
        }

    def process_message_stream(self, user_input: str):
        """
        流式处理用户消息 — 用于实时显示Agent思考过程
        逐步yield状态更新
        """
        self.memory.add_user_message(user_input)
        context = self.memory.get_context(self._get_system_prompt())
        tool_calls_log = []

        yield {"type": "thinking", "content": "正在分析你的需求..."}

        for iteration in range(5):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=context,
                tools=FUNCTIONS,
                tool_choice="auto",
                temperature=0.3,
            )

            message = response.choices[0].message

            if not message.tool_calls:
                reply = message.content or "操作已完成。"
                self.memory.add_assistant_message(reply)
                yield {
                    "type": "final",
                    "reply": reply,
                    "tool_calls": tool_calls_log,
                    "tokens": response.usage.total_tokens if response.usage else 0,
                }
                return

            for tc in message.tool_calls:
                func_name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    args = {}

                yield {
                    "type": "calling",
                    "function": func_name,
                    "arguments": args,
                    "content": f"🔄 正在执行: {func_name}({json.dumps(args, ensure_ascii=False)})"
                }

                log_entry = {"function": func_name, "arguments": args, "status": "pending", "result": ""}

                if func_name in FUNCTION_MAP:
                    try:
                        result = FUNCTION_MAP[func_name](**args)
                        log_entry["status"] = "success"
                        log_entry["result"] = result
                    except Exception as e:
                        result = f"执行失败: {str(e)}"
                        log_entry["status"] = "error"
                        log_entry["result"] = result
                else:
                    result = f"未知函数: {func_name}"
                    log_entry["status"] = "error"
                    log_entry["result"] = result

                tool_calls_log.append(log_entry)

                yield {"type": "result", "content": result}

                context.append({
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [tc]
                })
                context.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result
                })

        yield {"type": "final", "reply": "操作已执行完毕。请问还有其他需要吗？", "tool_calls": tool_calls_log, "tokens": 0}

    def reset_conversation(self):
        """重置对话记忆"""
        self.memory.clear()
