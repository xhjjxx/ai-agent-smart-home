"""
智能家居AI助手 — Streamlit前端 v2.1
展示：Chat界面 + 设备仪表盘 + Agent思考过程 + RAG知识库 + TTS语音
"""

import json
import os
import streamlit as st

from agent_core import SmartHomeAgent
from devices.smart_devices import get_all_devices
from tts_engine import TTSEngine, VOICE_OPTIONS

# ========== 页面配置 ==========
st.set_page_config(
    page_title="HomeMate - 智能家居AI助手",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ========== 样式 ==========
st.markdown("""
<style>
    .device-card { background:#f8f9fa; border:1px solid #e0e0e0; border-radius:8px; padding:12px; margin-bottom:8px; }
    .device-card.on { border-left:4px solid #4CAF50; background:#f1f8e9; }
    .device-card.off { border-left:4px solid #bdbdbd; }
    .device-name { font-weight:600; font-size:14px; }
    .device-status { font-size:12px; color:#666; }
    .tool-call { background:#f5f5f5; border-radius:4px; padding:8px 12px; margin:4px 0; font-size:13px; font-family:monospace; border-left:3px solid #1976D2; }
    .tool-result { background:#E8F5E9; border-radius:4px; padding:8px 12px; margin:4px 0; font-size:13px; border-left:3px solid #4CAF50; }
    .rag-result { background:#FFF3E0; border-radius:4px; padding:8px 12px; margin:4px 0; font-size:13px; border-left:3px solid #FF9800; }
    [data-testid="stSidebar"] { min-width:320px; }
</style>
""", unsafe_allow_html=True)

# ========== Session 状态初始化 ==========
for key, default in [
    ("agent", None),
    ("messages", []),
    ("api_key_configured", False),
    ("tts_enabled", False),
    ("tts_voice", "zh-CN-XiaoxiaoNeural"),
    ("kb_ready", False),
]:
    if key not in st.session_state:
        st.session_state[key] = default


# ========== 辅助函数 ==========

def generate_tts(text: str) -> str:
    try:
        engine = TTSEngine(voice=st.session_state.tts_voice)
        return engine.synthesize_with_cache(text, max_length=500)
    except Exception as e:
        import traceback
        st.warning(f"语音生成失败: {e}")
        return ""


def render_audio_player(audio_path: str, key: str):
    if os.path.exists(audio_path):
        with open(audio_path, "rb") as f:
            audio_bytes = f.read()
        st.audio(audio_bytes, format="audio/mp3")


def render_tool_calls(tool_calls):
    has_rag = any(tc["function"] == "query_knowledge_base" for tc in tool_calls)
    label = "Agent思考过程" + (" 📚知识库" if has_rag else "")
    with st.expander(label, expanded=False):
        for tc in tool_calls:
            is_rag = tc["function"] == "query_knowledge_base"
            cls = "rag-result" if is_rag else "tool-call"
            icon = "📚" if is_rag else "🔧"
            args_str = json.dumps(tc["arguments"], ensure_ascii=False)
            st.markdown(f'<div class="{cls}">{icon} <b>{tc["function"]}</b>({args_str})</div>',
                        unsafe_allow_html=True)
            if tc.get("result"):
                if is_rag:
                    with st.expander("查看检索到的手册内容", expanded=False):
                        st.markdown(tc["result"])
                else:
                    st.markdown(f'<div class="tool-result">📋 {tc["result"]}</div>',
                                unsafe_allow_html=True)


def process_and_show_response(prompt_text):
    """统一处理 Agent 回复：显示用户消息 → Agent 处理 → 显示回复 → 保存到历史"""
    # 用户消息
    with st.chat_message("user"):
        st.markdown(prompt_text)

    # Agent 处理
    with st.chat_message("assistant"):
        with st.status("🤖 HomeMate正在思考...", expanded=False) as status:
            result = st.session_state.agent.process_message(prompt_text)
            status.update(label="✅ 操作完成", expanded=False)

        st.markdown(result["reply"])

        tool_calls = result.get("tool_calls", [])
        if tool_calls:
            render_tool_calls(tool_calls)

        # TTS
        audio_path = None
        if st.session_state.tts_enabled and result.get("reply"):
            audio_path = generate_tts(result["reply"])
            if audio_path:
                render_audio_player(audio_path, key=f"audio_{len(st.session_state.messages)}")

        # 保存 assistant 消息
        msg = {"role": "assistant", "content": result["reply"], "tool_calls": tool_calls}
        if audio_path:
            msg["audio_path"] = audio_path
        st.session_state.messages.append(msg)


def _has_unprocessed_user_msg():
    """检查最后一条是否是未回复的用户消息（由按钮触发）"""
    msgs = st.session_state.messages
    n = len(msgs)
    if n == 0:
        return False
    last = msgs[-1]
    if last.get("role") != "user":
        return False
    if n >= 2 and msgs[-2].get("role") == "assistant":
        return False
    return True


# ========== 侧栏 ==========
with st.sidebar:
    st.title("🏠 HomeMate")
    st.caption("智能家居AI Agent · RAG+TTS v2.1")
    st.divider()

    st.subheader("🔑 配置")
    api_key = st.text_input("DeepSeek API Key", type="password",
                            placeholder="sk-...",
                            value=os.getenv("DEEPSEEK_API_KEY", ""))
    base_url = st.text_input("Base URL(可选)",
                              value=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"))

    if st.button("🚀 启动Agent", use_container_width=True, type="primary"):
        if not api_key:
            st.error("请输入 DeepSeek API Key")
        else:
            st.session_state.agent = SmartHomeAgent(api_key=api_key, base_url=base_url)
            st.session_state.messages = []
            st.session_state.api_key_configured = True
            st.session_state.kb_ready = False
            st.rerun()

    if st.session_state.api_key_configured:
        if st.button("🔄 重置对话", use_container_width=True):
            if st.session_state.agent:
                st.session_state.agent.reset_conversation()
            st.session_state.messages = []
            st.rerun()

    # TTS
    st.divider()
    st.subheader("🎤 语音设置")
    st.session_state.tts_enabled = st.toggle("启用语音播报", value=st.session_state.tts_enabled)
    if st.session_state.tts_enabled:
        from tts_engine import VOICE_OPTIONS
        voice_label = st.selectbox(
            "语音选择", options=list(VOICE_OPTIONS.keys()), index=0,
            format_func=lambda x: {"xiaoxiao": "晓晓(女声-推荐)", "yunxi": "云希(男声)",
                                     "xiaoyi": "晓伊(女声-活泼)", "yunjian": "云健(男声-稳重)"}.get(x, x))
        st.session_state.tts_voice = VOICE_OPTIONS[voice_label]

    # 知识库
    st.divider()
    st.subheader("📚 产品手册")
    if st.session_state.api_key_configured:
        if st.button("📖 加载知识库", use_container_width=True):
            with st.spinner("构建索引中..."):
                try:
                    from rag_knowledge import KnowledgeBase
                    kb = KnowledgeBase()
                    r = kb.initialize(force_rebuild=True)
                    st.session_state.kb_ready = True
                    st.session_state.kb_stats = r
                    st.success(f'已加载 ({r.get("chunks","?")} 个片段)')
                    st.rerun()
                except Exception as e:
                    st.error(f"加载失败: {e}")
        if st.session_state.kb_ready:
            s = st.session_state.kb_stats
            st.caption(f'✅ 就绪 · {s.get("chunks","?")} 片段 · {s.get("mode","")}')
        else:
            st.caption("点击加载后可查询产品手册")

    # 设备状态
    st.divider()
    st.subheader("📊 设备状态")
    for d in get_all_devices():
        on = d["status"] in ("on", "open", "locked")
        cls = "device-card on" if on else "device-card off"
        info = d["name"]
        if d["type"] == "light":
            extra = f'亮度{"🟡" if d["brightness"]>0 else "⚪"} {d["brightness"]}%'
        elif d["type"] == "air_conditioner":
            extra = f'{d["temperature"]}°C'
        elif d["type"] == "curtain":
            extra = f'{d["position"]}%'
        elif d["type"] == "door_lock":
            extra = "🔒 已锁" if d["status"]=="locked" else "🔓 未锁"
        else:
            extra = str(d["status"])
        st.markdown(f'<div class="{cls}"><div class="device-name">{info}</div>'
                    f'<div class="device-status">{extra}</div></div>', unsafe_allow_html=True)

    st.divider()
    st.caption("v2.1 | AI Agent + RAG + TTS")


# ========== 主面板 ==========
col1, col2 = st.columns([2, 1])

with col1:
    st.title("💬 与 HomeMate 对话")
    st.caption("自然语言控制家居 | 查询产品手册 | 语音播报")

    # 快捷场景按钮
    if st.session_state.api_key_configured:
        st.markdown("**快捷场景：**")
        c1, c2, c3, c4 = st.columns(4)
        btns = [("🌙 晚安", "帮我设置晚安模式"), ("🎬 观影", "进入观影模式"),
                ("🚪 离家", "我出门了"), ("🏠 回家", "我回来了")]
        for col, (label, prompt) in zip([c1, c2, c3, c4], btns):
            with col:
                if st.button(label, use_container_width=True,
                             key=f"scene_{label}"):
                    st.session_state.messages.append({"role": "user", "content": prompt})
                    st.rerun()

    st.divider()

    # 显示历史消息（排除最后一条未处理的 user 消息）
    pending = _has_unprocessed_user_msg()
    display_msgs = st.session_state.messages[:-1] if pending else st.session_state.messages

    for idx, msg in enumerate(display_msgs):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("role") == "assistant" and msg.get("tool_calls"):
                render_tool_calls(msg["tool_calls"])
            if msg.get("role") == "assistant" and msg.get("audio_path"):
                render_audio_player(msg["audio_path"], key=f"hist_audio_{idx}")

    # 处理未回复的消息（按钮触发的）
    if pending and st.session_state.api_key_configured and st.session_state.agent:
        prompt_text = st.session_state.messages[-1]["content"]
        process_and_show_response(prompt_text)
        st.rerun()

    # 用户手动输入
    if st.session_state.api_key_configured and st.session_state.agent:
        if prompt := st.chat_input("说点什么... 比如「把客厅灯调到50%」或「空调不制冷怎么办」"):
            st.session_state.messages.append({"role": "user", "content": prompt})
            process_and_show_response(prompt)
            st.rerun()

    # 提示信息
    if not st.session_state.api_key_configured:
        st.info("👈 请在左侧输入 DeepSeek API Key 并启动 Agent")
    elif not st.session_state.messages:
        st.info("**试试这些：**\n\n"
                "- **设备控制**：「打开客厅灯」「卧室空调26度」「离家模式」\n"
                "- **知识库**：「空调不制冷怎么办」「门锁怎么安装」「晚安模式是什么」\n"
                "- **语音**：左侧开启「启用语音播报」")


with col2:
    st.title("📋 设备概览")
    try:
        devices = get_all_devices()
        groups = {
            "客厅": [d for d in devices if "living_room" in d["id"]],
            "卧室": [d for d in devices if "bedroom" in d["id"]],
            "其他": [d for d in devices if not any(k in d["id"]
                                                    for k in ["living_room","bedroom"])],
        }
        for gname, devs in groups.items():
            if devs:
                st.markdown(f"**{gname}**")
                for d in devs:
                    icons = {"on":"🟢","off":"⚫","open":"🟢","closed":"⚫",
                            "locked":"🔒","unlocked":"🔓"}
                    ic = icons.get(d["status"],"⚪")
                    det = ""
                    if d["type"]=="light": det = f' {d["brightness"]}%'
                    elif d["type"]=="air_conditioner": det = f' {d["temperature"]}°C'
                    st.markdown(f"{ic} <b>{d['name']}</b>{det}", unsafe_allow_html=True)
                st.divider()
    except Exception:
        pass

    st.markdown("---")
    st.markdown("**示例指令**")
    for ex in ["把客厅灯调到50%", "空调不制冷怎么办", "智能门锁安装步骤",
               "离家模式", "如何连接WiFi"]:
        st.caption(f"🔹 {ex}")
