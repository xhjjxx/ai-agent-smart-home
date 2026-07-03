"""
RAG 知识库检索模块
知识来源: knowledge_base/product_manual.md
方案：BM25 关键词语义检索（零外部依赖，离线可用）
核心能力：文档分块 → 倒排索引构建 → 相关性排序 → 检索结果喂给LLM
"""

import os
import re
import math
from typing import List, Tuple, Optional
from collections import Counter


# ============ 配置 ============
MANUAL_PATH = os.path.join(os.path.dirname(__file__), "knowledge_base", "product_manual.md")
CHUNK_SIZE = 300   # 每段最大字符数


# ============ 文档分块（RAG核心步骤1：Chunking）============

def _split_into_chunks(text: str, chunk_size: int = CHUNK_SIZE) -> List[str]:
    """将 Markdown 文本按结构切分为语义块"""
    # 先按二级/三级标题分割
    sections = re.split(r'(?=^#{2,3}\s)', text, flags=re.MULTILINE)

    chunks = []
    for section in sections:
        section = section.strip()
        if not section:
            continue

        if len(section) <= chunk_size:
            chunks.append(section)
        else:
            sub_parts = re.split(r'(?<=[。！？\n])\s*', section)
            current = ""
            for part in sub_parts:
                part = part.strip()
                if not part:
                    continue
                if len(current) + len(part) <= chunk_size:
                    current += part
                else:
                    if current:
                        chunks.append(current.strip())
                    current = part
            if current:
                chunks.append(current.strip())

    # 去重
    seen = set()
    unique = []
    for c in chunks:
        key = c[:60]
        if key not in seen:
            seen.add(key)
            unique.append(c)

    return unique


def _load_and_chunk_manual() -> List[Tuple[str, str, dict]]:
    """读取产品手册并分块"""
    if not os.path.exists(MANUAL_PATH):
        raise FileNotFoundError(f"产品手册未找到: {MANUAL_PATH}")

    with open(MANUAL_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    chunks = _split_into_chunks(content)
    result = []
    for i, chunk in enumerate(chunks):
        chunk_id = f"manual_chunk_{i:04d}"
        title_match = re.search(r'^#{1,3}\s+(.+)$', chunk, re.MULTILINE)
        title = title_match.group(1) if title_match else f"段落 {i+1}"
        result.append((
            chunk,
            chunk_id,
            {"source": "product_manual.md", "chunk_index": i, "title": title}
        ))
    return result


# ============ BM25 检索器（RAG核心步骤2-3：Indexing + Retrieval）============

class KnowledgeBase:
    """
    产品手册知识库 — 基于 BM25 的关键词语义检索

    RAG 流程演示：
      1. Chunking: Markdown 文档 → 语义片段
      2. Indexing: 分词 → 倒排索引 → TF-IDF/BM25 权重计算
      3. Retrieval: 用户查询 → 分词 → BM25 打分 → Top-K 排序
      4. Generation: 检索结果 → 注入 LLM Prompt → 生成回答
    """

    def __init__(self):
        self.chunks = []               # 原始文档块 [(text, id, metadata)]
        self.inverted_index = {}       # token -> {doc_idx: tf}
        self.doc_lengths = []          # 每个doc的token数量
        self.avg_dl = 0                # 平均文档长度
        self._tokenized_docs = []      # 每个doc的分词缓存
        self._initialized = False

    # ---------- 分词 ----------

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        """
        轻量级中文分词：
        - 提取中文词汇、英文单词、数字
        - 对中文字符串做 bigram 切片（相邻两字）
        - 支持同义词扩展
        """
        tokens = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z0-9]+', text.lower())

        extended = []
        for t in tokens:
            extended.append(t)  # 保留原词

            # 中文 bigram 切片（提升中文召回率）
            if len(t) >= 2 and all('\u4e00' <= ch <= '\u9fff' for ch in t):
                for j in range(len(t) - 1):
                    extended.append(t[j:j + 2])
                # 三元组（长词）
                if len(t) >= 3:
                    for j in range(len(t) - 2):
                        extended.append(t[j:j + 3])

        # 同义词映射（提升模糊匹配）
        synonyms = {
            "空调": ["ac", "air", "冷气"],
            "灯": ["light", "照明"],
            "窗帘": ["curtain"],
            "门锁": ["lock", "door"],
            "温度": ["temp", "度"],
            "不制冷": ["制冷问题", "不出冷风", "没反应"],
            "安装": ["连接", "配置", "设置", "接入"],
            "故障": ["问题", "异常", "报错", "无法使用"],
            "晚安": ["goodnight", "睡眠", "睡觉"],
            "离家": ["leave_home", "外出", "出门"],
            "回家": ["arrive", "到家"],
            "观影": ["movie", "看电影"],
        }
        extra = []
        for tok in extended:
            if tok in synonyms:
                extra.extend(synonyms[tok])

        return extended + extra

    # ---------- 构建索引 ----------

    def initialize(self, force_rebuild: bool = False) -> dict:
        """初始化知识库：加载文档 → 分块 → 构建倒排索引"""
        chunks = _load_and_chunk_manual()
        if not chunks:
            raise RuntimeError("产品手册为空")

        self.chunks = chunks
        n = len(chunks)

        total_len = 0
        for i, (text, cid, meta) in enumerate(chunks):
            tokens = self._tokenize(text)
            self._tokenized_docs.append(tokens)

            doc_len = len(tokens)
            self.doc_lengths.append(doc_len)
            total_len += doc_len

            token_counts = Counter(tokens)
            for token, count in token_counts.items():
                if token not in self.inverted_index:
                    self.inverted_index[token] = {}
                self.inverted_index[token][i] = count

        self.avg_dl = total_len / max(n, 1)
        self._initialized = True

        vocab_size = len(self.inverted_index)
        return {
            "status": "built",
            "chunks": n,
            "mode": "BM25 Keyword Search",
            "vocab_size": vocab_size,
            "avg_doc_length": round(self.avg_dl, 1),
        }

    # ---------- BM25 打分 ----------

    def _bm25_score(self, query_tokens: List[str], doc_idx: int,
                    k1: float = 1.5, b: float = 0.75) -> float:
        """
        BM25 (Best Matching 25) 相关性评分算法
        经典信息检索算法，广泛用于搜索引擎和推荐系统
        """
        score = 0.0
        dl = self.doc_lengths[doc_idx]
        N = len(self.chunks)

        for qt in query_tokens:
            if qt not in self.inverted_index:
                continue

            posting = self.inverted_index[qt]
            df = len(posting)
            tf = posting.get(doc_idx, 0)

            if tf == 0:
                continue

            # IDF: Robertson-Sparck Jones 公式
            idf = math.log((N - df + 0.5) / (df + 0.5) + 1)

            # TF 归一化: 饱和函数防止长文档占优
            norm_tf = (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / self.avg_dl))

            score += idf * norm_tf

        return score

    # ---------- 查询 ----------

    def query(self, query_text: str, top_k: int = 3) -> List[dict]:
        """查询知识库，返回 Top-K 最相关段落"""
        if not self._initialized:
            self.initialize()

        query_tokens = self._tokenize(query_text)

        scores = []
        for i in range(len(self.chunks)):
            s = self._bm25_score(query_tokens, i)
            if s > 0:
                _, _, meta = self.chunks[i]
                scores.append({
                    "content": self.chunks[i][0],
                    "relevance_score": round(s, 4),
                    "title": meta.get("title", ""),
                    "_score": s,
                })

        scores.sort(key=lambda x: x["_score"], reverse=True)
        return scores[:top_k]

    def format_query_result(self, results: List[dict]) -> str:
        """将检索结果格式化为可读文本（注入 LLM Prompt 用）"""
        if not results:
            return "未在产品手册中找到相关信息。"

        lines = ["根据 HomeMate 产品手册，找到以下相关信息：\n"]
        for i, r in enumerate(results, 1):
            lines.append(f"【参考资料 {i}】{r['title']}")
            lines.append(f"(相关性评分: {r['relevance_score']})")
            lines.append(r["content"])
            lines.append("")
        return "\n".join(lines)

    def get_stats(self) -> dict:
        return {
            "total_chunks": len(self.chunks),
            "vocab_size": len(self.inverted_index),
            "mode": "BM25",
            "initialized": self._initialized,
        }


# ============ 便捷函数 ============

_kb_instance = None


def get_knowledge_base() -> KnowledgeBase:
    global _kb_instance
    if _kb_instance is None:
        _kb_instance = KnowledgeBase()
    return _kb_instance


def query_manual(query: str, top_k: int = 3) -> str:
    """便捷函数: 查询产品手册"""
    kb = get_knowledge_base()
    if not kb._initialized:
        kb.initialize()
    results = kb.query(query, top_k=top_k)
    return kb.format_query_result(results)


# ============ 独立测试 ============
if __name__ == "__main__":
    import sys

    print("=" * 50)
    print("HomeMate RAG Knowledge Base (BM25)")
    print("=" * 50)

    kb = KnowledgeBase()
    result = kb.initialize()
    print(f"\nStatus: {result}")

    queries = sys.argv[1:] if len(sys.argv) > 1 else [
        "空调不制冷怎么办",
        "如何安装智能门锁",
        "晚安模式是什么",
        "怎么连接WiFi",
    ]
    for q in queries:
        print(f"\n{'─' * 40}")
        print(f"Q: {q}")
        results = kb.query(q, top_k=2)
        print(kb.format_query_result(results))
