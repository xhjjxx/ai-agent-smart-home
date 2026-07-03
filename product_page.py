"""
HomeMate 产品展示页
独立的 Streamlit 着陆页，用于面试演示
访问方式: streamlit run product_page.py
"""

import streamlit as st
from pathlib import Path

st.set_page_config(
    page_title="HomeMate - 智能家居AI助手 | 产品展示",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ========== 自定义样式 ==========
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    * { font-family: 'Inter', -apple-system, sans-serif; }

    .hero {
        text-align: center;
        padding: 60px 20px 40px;
        background: linear-gradient(135deg, #2563eb 0%, #7c3aed 100%);
        border-radius: 20px;
        color: white;
        margin-bottom: 40px;
    }
    .hero h1 { font-size: 48px; font-weight: 800; margin-bottom: 8px; letter-spacing: -1px; }
    .hero .subtitle { font-size: 20px; opacity: 0.9; font-weight: 400; }
    .hero .badge {
        display: inline-block;
        background: rgba(255,255,255,0.2);
        padding: 6px 20px;
        border-radius: 20px;
        font-size: 14px;
        margin-top: 12px;
    }

    .feature-card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 16px;
        padding: 28px 24px;
        height: 100%;
        transition: box-shadow 0.2s;
    }
    .feature-card:hover { box-shadow: 0 8px 24px rgba(0,0,0,0.08); }
    .feature-card h3 { font-size: 18px; font-weight: 600; margin: 12px 0 8px; }
    .feature-card p { font-size: 14px; color: #6b7280; line-height: 1.6; }
    .feature-icon { font-size: 36px; }

    .section-title { font-size: 28px; font-weight: 700; margin-bottom: 24px; }
    .section-subtitle { font-size: 16px; color: #6b7280; margin-bottom: 32px; }

    .arch-box {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 12px;
    }
    .arch-box h4 { font-size: 15px; font-weight: 600; margin-bottom: 6px; }
    .arch-box p { font-size: 13px; color: #64748b; }

    .demo-btn {
        text-align: center;
        padding: 40px;
        background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
        border-radius: 20px;
        margin: 40px 0;
    }
    .demo-btn h2 { margin-bottom: 12px; }

    .tech-tag {
        display: inline-block;
        background: #f1f5f9;
        padding: 6px 16px;
        border-radius: 20px;
        font-size: 13px;
        font-weight: 500;
        margin: 4px;
        color: #475569;
    }

    .footer { text-align: center; padding: 40px 0; color: #9ca3af; font-size: 13px; }

    .stButton > button {
        border-radius: 12px;
        font-weight: 600;
        font-size: 16px;
        padding: 12px 32px;
    }
</style>
""", unsafe_allow_html=True)


# ========== Hero ==========
st.markdown("""
<div class="hero">
    <h1>🏠 HomeMate</h1>
    <div class="subtitle">AI 驱动的智能家居控制中枢</div>
    <div class="badge">AI Agent · RAG 知识库 · TTS 语音 · Function Calling</div>
</div>
""", unsafe_allow_html=True)


# ========== 核心功能 ==========
st.markdown('<div class="section-title">核心能力</div>', unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">🧠</div>
        <h3>AI Agent 智能体</h3>
        <p>基于 DeepSeek API 的 Function Calling 实现多轮对话意图解析。
        自动识别用户指令，调用对应设备控制函数完成操作。</p>
        <p style="margin-top:8px;color:#2563eb;font-size:13px;">
        → 自然语言控制 · 上下文记忆 · 工具调用
        </p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">📚</div>
        <h3>RAG 知识库检索</h3>
        <p>基于 BM25 关键词语义检索的产品手册知识库。
        用户提问时自动检索相关 Handbook 内容并注入 LLM Prompt 生成精准回答。</p>
        <p style="margin-top:8px;color:#2563eb;font-size:13px;">
        → 文档分块 · BM25 排序 · LLM 增强生成
        </p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">🎤</div>
        <h3>TTS 语音播报</h3>
        <p>集成 Edge-TTS 引擎，支持多种中文语音。
        AI 回答自动转为自然语音播报，支持晓晓/云希等多种声线。</p>
        <p style="margin-top:8px;color:#2563eb;font-size:13px;">
        → 零成本 · 离线可用 · 语音缓存
        </p>
    </div>
    """, unsafe_allow_html=True)


# ========== 场景演示 ==========
st.markdown("---")
st.markdown('<div class="section-title">场景演示</div>', unsafe_allow_html=True)

sc1, sc2 = st.columns(2)
with sc1:
    st.markdown("""
    <div class="arch-box">
        <h4>🌙 场景一：语音控制家居</h4>
        <p>「打开客厅灯」→ Agent 调用 turn_on_light → 灯亮<br>
        「卧室空调调到 26 度」→ Agent 调用 set_ac_temperature → 空调设置完成<br>
        「离家模式」→ Agent 调用 set_scene → 全屋灯空调关闭，门锁上</p>
    </div>
    """, unsafe_allow_html=True)
with sc2:
    st.markdown("""
    <div class="arch-box">
        <h4>📖 场景二：产品手册问答</h4>
        <p>「空调不制冷怎么办」→ RAG 检索故障排查章节 → LLM 生成排查流程<br>
        「智能门锁怎么安装」→ RAG 检索安装指南 → 返回分步说明<br>
        「晚安模式是什么」→ RAG 检索场景说明 → 解释执行动作</p>
    </div>
    """, unsafe_allow_html=True)


# ========== 架构 ==========
st.markdown("---")
st.markdown('<div class="section-title">技术架构</div>', unsafe_allow_html=True)

st.markdown("""
<div style="text-align:center;padding:20px;background:#f9fafb;border-radius:16px;border:1px solid #e5e7eb;">
    <p style="font-size:15px;color:#374151;line-height:2;">
    🧑 用户输入 → 🧠 DeepSeek LLM 意图解析 → 🛠️ Function Calling 执行<br>
    ↕ &nbsp; RAG 检索产品手册 &nbsp; ↕ &nbsp; TTS 语音合成输出<br>
    📦 ChromaDB/BM25 知识库 &nbsp;|&nbsp; 🎵 Edge-TTS 引擎
    </p>
</div>
""", unsafe_allow_html=True)


# ========== Demo 入口 ==========
st.markdown("---")
st.markdown("""
<div class="demo-btn">
    <h2>🚀 体验 HomeMate Demo</h2>
    <p style="color:#475569;margin-bottom:20px;">需要 DeepSeek API Key，本地部署运行</p>
</div>
""", unsafe_allow_html=True)

col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 1])
with col_btn1:
    if st.button("🎮 启动 Demo", use_container_width=True, type="primary"):
        st.info("请在终端执行: streamlit run app.py")
with col_btn2:
    if st.button("📂 查看源代码", use_container_width=True):
        st.info("GitHub: https://github.com/xhjjxx/ai-agent-smart-home")
with col_btn3:
    if st.button("📄 下载 PRD", use_container_width=True):
        prd_path = Path(__file__).parent / "PRD.md"
        if prd_path.exists():
            with open(prd_path, "rb") as f:
                st.download_button("确认下载", data=f, file_name="HomeMate_PRD.md", mime="text/markdown")
        else:
            st.info("PRD 文档就绪后可下载")


# ========== 技术栈 ==========
st.markdown("---")
st.markdown('<div class="section-title">技术栈</div>', unsafe_allow_html=True)

techs = [
    "Python 3.13", "Streamlit", "DeepSeek API", "OpenAI SDK",
    "ChromaDB", "Edge-TTS", "BM25 算法", "Function Calling",
    "RAG 架构", "中文 NLP 分词",
]
cols = st.columns(5)
for i, tech in enumerate(techs):
    with cols[i % 5]:
        st.markdown(f'<span class="tech-tag">{tech}</span>', unsafe_allow_html=True)


# ========== 连接 ==========
st.markdown("---")
st.markdown("""
<div class="footer">
    <p>HomeMate v2.1 · AI Agent Prototype · 广城理 游戏艺术设计 出品</p>
    <p style="margin-top:4px;">技术栈: Python + Streamlit + DeepSeek API + ChromaDB + Edge-TTS</p>
</div>
""", unsafe_allow_html=True)
