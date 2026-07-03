# HomeMate - 智能家居 AI 助手

🏠 **AI Agent + RAG 知识库 + TTS 语音** — 基于 Streamlit 和 DeepSeek API 的智能家居控制原型。

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Key
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# 编辑 secrets.toml，填入你的 DeepSeek API Key

# 3. 启动 Demo
streamlit run app.py

# 4. 启动产品展示页
streamlit run product_page.py
```

## 功能概览

| 功能 | 说明 | 技术栈 |
|------|------|--------|
| 🧠 AI Agent | 自然语言控制智能家居设备 | DeepSeek API + Function Calling |
| 📚 RAG 知识库 | 产品手册智能问答 | BM25 语义检索 |
| 🎤 TTS 语音 | AI 回答自动语音播报 | Edge-TTS |
| 🏠 设备模拟 | 9 个虚拟设备，全屋覆盖 | Python 内存状态管理 |
| 🌙 场景模式 | 4 种预设场景一键切换 | Function Calling |

## 项目结构

```
ai-agent-smart-home/
├── app.py                  # 主应用（聊天 + 设备仪表盘）
├── product_page.py         # 产品展示页
├── agent_core.py           # Agent 核心逻辑
├── rag_knowledge.py        # RAG 知识库检索
├── tts_engine.py           # TTS 语音合成
├── memory.py               # 对话记忆管理
├── PRD.md                  # 产品需求文档
├── requirements.txt        # Python 依赖
├── devices/smart_devices.py # 设备模拟层
└── knowledge_base/          # 产品手册
```

## 部署到 Streamlit Cloud

1. 推送代码到 GitHub
2. 登录 [Streamlit Cloud](https://streamlit.io/cloud)
3. 点击 "New app" → 选择本仓库
4. 在 Settings → Secrets 中添加：
   ```toml
   DEEPSEEK_API_KEY = "sk-xxx"
   ```
5. 部署完成 ✅

## 技术栈

Python 3.13 · Streamlit · DeepSeek API · ChromaDB · Edge-TTS · BM25

## 许可证

MIT
