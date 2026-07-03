"""
TTS 语音合成模块
基于 edge-tts（免费、离线、中文语音质量优秀）
输出为 MP3 格式，可在 Streamlit 中直接播放
"""

import os
import asyncio
import tempfile
from typing import Optional

import edge_tts

# ============ 配置 ============
AUDIO_DIR = os.path.join(os.path.dirname(__file__), "audio")
os.makedirs(AUDIO_DIR, exist_ok=True)

# 中文语音选项
VOICE_OPTIONS = {
    "xiaoxiao": "zh-CN-XiaoxiaoNeural",  # 女声，推荐（自然、亲切）
    "yunxi": "zh-CN-YunxiNeural",        # 男声
    "xiaoyi": "zh-CN-XiaoyiNeural",      # 女声（活泼）
    "yunjian": "zh-CN-YunjianNeural",    # 男声（稳重）
}

DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"
DEFAULT_RATE = "+0%"      # 语速：-50% 到 +50%
DEFAULT_VOLUME = "+0%"    # 音量：-50% 到 +50%


class TTSEngine:
    """语音合成引擎"""

    def __init__(self, voice: str = DEFAULT_VOICE, rate: str = DEFAULT_RATE, volume: str = DEFAULT_VOLUME):
        self.voice = voice
        self.rate = rate
        self.volume = volume

    def synthesize(self, text: str, filename: Optional[str] = None) -> str:
        """
        将文本转为语音，返回音频文件路径
        - text: 要朗读的文本
        - filename: 输出文件名（不含路径），默认自动生成
        """
        if not text or not text.strip():
            raise ValueError("文本内容为空")

        if filename is None:
            # 用文本前 30 个字符的哈希生成唯一文件名
            import hashlib
            text_hash = hashlib.md5(text.encode()).hexdigest()[:12]
            filename = f"tts_{text_hash}.mp3"
        elif not filename.endswith(".mp3"):
            filename += ".mp3"

        output_path = os.path.join(AUDIO_DIR, filename)

        # 如果已有缓存，直接返回
        if os.path.exists(output_path):
            return output_path

        # 使用 asyncio 同步执行
        async def _run():
            communicate = edge_tts.Communicate(
                text=text,
                voice=self.voice,
                rate=self.rate,
                volume=self.volume,
            )
            await communicate.save(output_path)

        asyncio.run(_run())
        return output_path

    def synthesize_with_cache(self, text: str, max_length: int = 500) -> str:
        """
        带长度截断的合成（避免生成过长的音频文件）
        - 超过 max_length 字符时，取最后 max_length 字符
        - 返回音频路径
        """
        if len(text) > max_length:
            text = text[:max_length] + "……"
        return self.synthesize(text)

    def list_voices(self) -> dict:
        """列出可用的中文语音"""
        return VOICE_OPTIONS.copy()


# ============ 全局单例 ============

_tts_engine = None


def get_tts_engine() -> TTSEngine:
    """获取全局 TTS 引擎单例"""
    global _tts_engine
    if _tts_engine is None:
        _tts_engine = TTSEngine()
    return _tts_engine


def text_to_speech(text: str, voice: str = DEFAULT_VOICE) -> str:
    """便捷函数: 文本转语音，返回音频文件路径"""
    engine = TTSEngine(voice=voice)
    return engine.synthesize(text)


# ============ 独立测试 ============
if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        text = " ".join(sys.argv[1:])
    else:
        text = "你好，我是HomeMate智能家居助手。有什么可以帮你的吗？"

    engine = TTSEngine()
    path = engine.synthesize(text)
    print(f"✅ 语音已生成: {path}")
    print(f"📄 文件大小: {os.path.getsize(path) / 1024:.1f} KB")
