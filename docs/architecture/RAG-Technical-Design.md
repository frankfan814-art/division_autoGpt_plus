# RAG 技术方案

> **版本**: 1.0.0
> **最后更新**: 2026-02-07
> **相关文档**: [PRD](../PRD.md) | [Multi-Agent 架构](./Multi-Agent-Architecture.md) | [Prompt Engineering 指南](./Prompt-Engineering-Guide.md)

---

## 目录

- [1. 总体设计](#1-总体设计)
- [2. 数据分类与 Chunk 策略](#2-数据分类与-chunk-策略)
- [3. Embedding 模型选型](#3-embedding-模型选型)
- [4. 向量数据库 Schema](#4-向量数据库-schema)
- [5. 索引管理](#5-索引管理)
- [6. 检索 Pipeline](#6-检索-pipeline)
- [7. 上下文组装策略](#7-上下文组装策略)
- [8. 滚动摘要机制](#8-滚动摘要机制)
- [9. 事实库（Fact Store）设计](#9-事实库fact-store设计)
- [10. 性能与成本](#10-性能与成本)
- [11. 部署方案](#11-部署方案)

---

## 1. 总体设计

### 1.1 为什么需要 RAG

2000 章 × 3000 字 = 600 万字的长篇小说面临的核心挑战：

| 挑战 | 描述 | RAG 如何解决 |
|------|------|-------------|
| **上下文窗口限制** | 即使 128K 上下文也只能装约 50 章 | 按需检索，只注入相关片段 |
| **设定一致性** | 第 1500 章需记住第 50 章的设定 | 设定入库，随时可检索 |
| **人物状态追踪** | 角色境界/位置/关系持续变化 | 结构化状态 + 向量检索 |
| **伏笔管理** | 跨数百章的伏笔需准确回收 | 伏笔索引 + 语义检索 |
| **成本控制** | 不可能每次调用注入全量设定 | 按需检索，节省 token |

### 1.2 RAG 在系统中的位置

```
┌─────────────────────────────────────────────────────────────┐
│                     章节生成 Pipeline                        │
│                                                              │
│  M12 章节规格 ──────┐                                        │
│                     ▼                                        │
│              ┌──────────────┐                                │
│              │  检索协调器   │                                │
│              │  (Retriever)  │                                │
│              └──────┬───────┘                                │
│         ┌───────┬───┴───┬───────┐                            │
│         ▼       ▼       ▼       ▼                            │
│   ┌─────────┐┌─────┐┌──────┐┌───────┐                       │
│   │向量数据库││事实库││状态库││摘要库  │                       │
│   │(设定检索)││(PG) ││(PG)  ││(Redis)│                       │
│   └─────────┘└─────┘└──────┘└───────┘                       │
│         │       │       │       │                            │
│         └───────┴───┬───┴───────┘                            │
│                     ▼                                        │
│              ┌──────────────┐                                │
│              │  上下文组装器 │                                │
│              │  (Assembler) │                                │
│              └──────┬───────┘                                │
│                     ▼                                        │
│              ┌──────────────┐                                │
│              │ Prompt Builder│  → 注入到 M13 Prompt          │
│              └──────────────┘                                │
│                     ▼                                        │
│              ┌──────────────┐                                │
│              │  LLM 调用     │  → 生成章节正文               │
│              └──────────────┘                                │
└─────────────────────────────────────────────────────────────┘
```

### 1.3 四大存储协同

| 存储 | 类型 | 职责 | 数据规模预估 |
|------|------|------|-------------|
| **向量数据库** | Weaviate / Pinecone | 语义检索：世界设定、事实、章节片段 | ≈10万条向量 |
| **关系数据库** (PostgreSQL) | 结构化存储 | 事实库、人物状态、伏笔状态 | ≈50万条记录 |
| **Redis** | 缓存 | 滚动摘要、热点检索缓存 | ≈2000条 |
| **文件存储** (S3/本地) | 原文存储 | 章节全文、设定原文 | ≈2000文件 |

---

## 2. 数据分类与 Chunk 策略

### 2.1 入库数据分类

系统中需要被 RAG 检索的数据分为以下类别：

| 类别 | 来源模块 | 更新频率 | 检索场景 | Chunk 策略 |
|------|---------|---------|---------|-----------|
| **世界规则** | M03 | 极低（项目初始化后基本不变） | M13 生成时检索世界约束 | 按法则条目，每条一个 chunk |
| **修炼体系** | M04 | 极低 | M13 需确认境界设定 | 按境界，每个境界一个 chunk |
| **金手指设定** | M05 | 低 | M13 涉及主角能力时 | 整体一个 chunk |
| **功法法宝** | M06 | 低 | M13 涉及功法/法宝时 | 每个功法/法宝一个 chunk |
| **势力设定** | M07 | 低 | M13 涉及势力时 | 每个势力一个 chunk |
| **时间轴事件** | M08 | 低 | M12 生成规格时 | 每个事件一个 chunk |
| **角色设定** | M10（初始） | 中（每章更新） | M13 涉及角色时 | 每个角色一个 chunk（动态更新） |
| **章节事实** | M14 提取 | 高（每章新增） | M13 生成时、M14 校验时 | 每条事实一个 chunk |
| **章节摘要** | 每章生成 | 高 | M13 生成时获取前文 | 每章一个 chunk |
| **章节片段** | M13 输出 | 高 | 风格参考、上下文衔接 | 每章分 3-5 段 |

### 2.2 Chunk 策略详解

#### 策略一：设定类数据 — 结构化条目 Chunk

适用于 M03-M07 的世界设定数据。

```python
class SettingChunker:
    """设定类数据分块器"""

    def chunk_world_rules(self, world_rules: dict) -> list[Chunk]:
        """将世界规则拆分为独立条目"""
        chunks = []

        # 每条天地法则 → 一个 chunk
        for law in world_rules.get("heavenly_laws", []):
            chunks.append(Chunk(
                id=f"world_rule_{law['name']}",
                content=self._format_law(law),
                metadata={
                    "source_module": "M03",
                    "category": "world_rule",
                    "sub_category": "heavenly_law",
                    "entity_name": law["name"],
                    "importance": "high",
                    "version": world_rules.get("version", 1),
                },
                # 不做字数截断，法则条目通常 100-300 字
            ))

        # 每条因果规则 → 一个 chunk
        for rule in world_rules.get("karma_rules", []):
            chunks.append(Chunk(
                id=f"karma_{rule['name']}",
                content=self._format_karma(rule),
                metadata={
                    "source_module": "M03",
                    "category": "world_rule",
                    "sub_category": "karma_rule",
                    "entity_name": rule["name"],
                    "importance": "high",
                },
            ))

        # 每条禁止事项 → 一个 chunk
        for prohibition in world_rules.get("prohibitions", []):
            chunks.append(Chunk(
                id=f"prohibition_{prohibition['name']}",
                content=f"[绝对禁止] {prohibition['description']}",
                metadata={
                    "source_module": "M03",
                    "category": "world_rule",
                    "sub_category": "prohibition",
                    "importance": "critical",
                },
            ))

        return chunks

    def chunk_cultivation_system(self, system: dict) -> list[Chunk]:
        """将修炼体系拆分为境界条目"""
        chunks = []
        for realm in system.get("realms", []):
            content = (
                f"境界：{realm['name']}\n"
                f"层级：{realm.get('level', '未知')}\n"
                f"小境界：{', '.join(realm.get('sub_levels', ['初期','中期','后期','圆满']))}\n"
                f"基础寿命：{realm.get('base_lifespan', '未知')}年\n"
                f"突破条件：{realm.get('breakthrough_condition', '未知')}\n"
                f"战力范围：{realm.get('power_range', '未知')}"
            )
            chunks.append(Chunk(
                id=f"realm_{realm['name']}",
                content=content,
                metadata={
                    "source_module": "M04",
                    "category": "cultivation",
                    "entity_name": realm["name"],
                    "realm_level": realm.get("level", 0),
                    "importance": "high",
                },
            ))
        return chunks

    def chunk_faction(self, faction: dict) -> list[Chunk]:
        """每个势力一个 chunk"""
        content = (
            f"势力名称：{faction['name']}\n"
            f"势力等级：{faction.get('level', '未知')}\n"
            f"势力类型：{faction.get('type', '未知')}\n"
            f"领导者：{faction.get('leader', '未知')}\n"
            f"总部位置：{faction.get('headquarters', '未知')}\n"
            f"核心资源：{', '.join(faction.get('resources', []))}\n"
            f"盟友：{', '.join(faction.get('allies', []))}\n"
            f"敌对：{', '.join(faction.get('enemies', []))}\n"
            f"描述：{faction.get('description', '')}"
        )
        return [Chunk(
            id=f"faction_{faction['name']}",
            content=content,
            metadata={
                "source_module": "M07",
                "category": "faction",
                "entity_name": faction["name"],
                "importance": "high",
            },
        )]
```

#### 策略二：事实类数据 — 短文本原子 Chunk

适用于 M14 提取的每章事实。

```python
class FactChunker:
    """事实类数据分块器"""

    MAX_FACT_LENGTH = 200  # 单条事实最长字符数

    def chunk_chapter_facts(
        self, chapter_number: int, facts: list[dict]
    ) -> list[Chunk]:
        """每条事实一个 chunk"""
        chunks = []
        for i, fact in enumerate(facts):
            content = fact["content"]
            if len(content) > self.MAX_FACT_LENGTH:
                content = content[:self.MAX_FACT_LENGTH] + "..."

            chunks.append(Chunk(
                id=f"fact_ch{chapter_number}_{i:03d}",
                content=content,
                metadata={
                    "source_module": "M14",
                    "category": "fact",
                    "fact_type": fact["type"],
                    "chapter": chapter_number,
                    "entities": fact.get("entities", []),
                    "importance": fact.get("importance", "medium"),
                    "created_at": fact.get("created_at"),
                },
            ))
        return chunks
```

#### 策略三：章节内容 — 段落级 Chunk

适用于已生成的章节正文（用于风格参考和上下文衔接）。

```python
class ChapterChunker:
    """章节正文分块器"""

    TARGET_CHUNK_SIZE = 500       # 目标 chunk 大小（字符）
    OVERLAP_SIZE = 100            # 重叠大小（字符）
    MIN_CHUNK_SIZE = 200          # 最小 chunk 大小

    def chunk_chapter(
        self, chapter_number: int, title: str, content: str
    ) -> list[Chunk]:
        """将章节正文按段落分块，带重叠"""
        paragraphs = [p.strip() for p in content.split("\n") if p.strip()]
        chunks = []
        current_text = ""
        chunk_index = 0

        for para in paragraphs:
            if len(current_text) + len(para) > self.TARGET_CHUNK_SIZE:
                if len(current_text) >= self.MIN_CHUNK_SIZE:
                    chunks.append(self._make_chunk(
                        chapter_number, title, chunk_index, current_text
                    ))
                    chunk_index += 1
                    # 重叠：保留上一块的尾部
                    overlap = current_text[-self.OVERLAP_SIZE:]
                    current_text = overlap + "\n" + para
                else:
                    current_text += "\n" + para
            else:
                current_text += ("\n" if current_text else "") + para

        # 处理末尾
        if current_text.strip() and len(current_text) >= self.MIN_CHUNK_SIZE:
            chunks.append(self._make_chunk(
                chapter_number, title, chunk_index, current_text
            ))

        return chunks

    def _make_chunk(
        self, chapter_number: int, title: str, index: int, text: str
    ) -> Chunk:
        return Chunk(
            id=f"chapter_{chapter_number}_seg{index:02d}",
            content=text,
            metadata={
                "source_module": "M13",
                "category": "chapter_content",
                "chapter": chapter_number,
                "title": title,
                "segment_index": index,
                "char_count": len(text),
            },
        )
```

### 2.3 Chunk 规格汇总

| 数据类别 | 平均 Chunk 大小 | Chunk 数量/项 | 2000章预估总 Chunk 数 |
|---------|---------------|-------------|---------------------|
| 世界规则 | 150 字 | ≈30 条 | 30 |
| 修炼体系 | 200 字 | ≈15 条 | 15 |
| 金手指 | 300 字 | ≈5 条 | 5 |
| 功法法宝 | 200 字 | ≈40 条 | 40 |
| 势力设定 | 250 字 | ≈20 条 | 20 |
| 时间轴事件 | 100 字 | ≈100 条 | 100 |
| 角色设定 | 300 字 | ≈30 角色 | 30 |
| 章节事实 | 50 字 | ≈10 条/章 | **20,000** |
| 章节摘要 | 80 字 | 1 条/章 | 2,000 |
| 章节片段 | 500 字 | ≈5 段/章 | **10,000** |
| **合计** | | | **≈32,240** |

---

## 3. Embedding 模型选型

### 3.1 候选模型对比

| 模型 | 维度 | 中文能力 | 延迟 | 成本 | 部署方式 |
|------|------|---------|------|------|---------|
| **text-embedding-3-small** (OpenAI) | 1536 | 良好 | ≈50ms | $0.02/1M tokens | API |
| **text-embedding-3-large** (OpenAI) | 3072 | 优秀 | ≈80ms | $0.13/1M tokens | API |
| **bge-large-zh-v1.5** (BAAI) | 1024 | 优秀（中文专项） | ≈10ms | 免费 | 本地 |
| **bge-m3** (BAAI) | 1024 | 优秀（多语言） | ≈15ms | 免费 | 本地 |
| **m3e-large** (Moka AI) | 768 | 优秀（中文专项） | ≈10ms | 免费 | 本地 |

### 3.2 推荐方案

**分层选型**：

| 数据类别 | 推荐模型 | 理由 |
|---------|---------|------|
| **设定类**（M03-M07，低频更新） | `bge-large-zh-v1.5` 本地部署 | 中文效果最好，一次性嵌入，成本为零 |
| **事实/摘要**（高频写入） | `text-embedding-3-small` API | 高吞吐、稳定，成本极低 |
| **章节片段**（大量数据） | `bge-large-zh-v1.5` 本地部署 | 数据量大，本地部署省成本 |

**Embedding 成本预估**（如全部使用 OpenAI API）：

```
32,240 chunks × 平均 200 字/chunk × 1.3 tokens/字 ≈ 8.4M tokens
成本 = 8.4M × $0.02/1M = $0.17（总计，一次性）
增量成本 ≈ 每章 $0.00008（≈10 chunks × 200字 × $0.02/1M）
```

> ✅ Embedding 成本可以忽略不计。

### 3.3 本地部署方案

```python
from sentence_transformers import SentenceTransformer

class EmbeddingService:
    """Embedding 服务 — 支持本地和 API 双模式"""

    def __init__(self, config: EmbeddingConfig):
        self.config = config

        if config.mode == "local":
            self.model = SentenceTransformer(
                config.local_model_name,  # "BAAI/bge-large-zh-v1.5"
                device=config.device       # "cuda" or "cpu"
            )
        else:
            from openai import OpenAI
            self.client = OpenAI(api_key=config.api_key)

    def embed(self, texts: list[str]) -> list[list[float]]:
        """批量生成 embedding"""
        if self.config.mode == "local":
            return self.model.encode(
                texts,
                batch_size=self.config.batch_size,  # 32
                normalize_embeddings=True,
                show_progress_bar=False
            ).tolist()
        else:
            response = self.client.embeddings.create(
                model=self.config.api_model_name,  # "text-embedding-3-small"
                input=texts
            )
            return [item.embedding for item in response.data]

    def embed_single(self, text: str) -> list[float]:
        """单条 embedding"""
        return self.embed([text])[0]


class EmbeddingConfig:
    mode: str = "local"                        # "local" | "api"
    local_model_name: str = "BAAI/bge-large-zh-v1.5"
    api_model_name: str = "text-embedding-3-small"
    api_key: str = ""
    device: str = "cuda"
    batch_size: int = 32
    dimension: int = 1024                      # bge-large-zh = 1024
```

---

## 4. 向量数据库 Schema

### 4.1 选型：Weaviate（推荐）/ Pinecone

| 特性 | Weaviate | Pinecone |
|------|---------|---------|
| 部署 | 自托管 / 云 | 纯云托管 |
| 成本 | 开源免费（自托管） | 按量付费 |
| 过滤 | 强大的结构化过滤 | 支持 metadata 过滤 |
| 中文 | 内置中文分词 | 不分词（纯向量） |
| 混合搜索 | 向量 + BM25 | 仅向量 |
| 多租户 | 原生支持 | 通过 namespace |

**推荐 Weaviate**：支持混合搜索（向量 + 关键词），自托管无额外成本，过滤能力强。

### 4.2 Collection 设计

```python
# Weaviate Schema 定义

COLLECTIONS = {
    "NovelSetting": {
        "description": "小说设定数据（世界规则、修炼体系、势力等）",
        "vectorizer": "none",  # 外部 embedding
        "properties": [
            {"name": "content",        "dataType": ["text"],    "description": "设定内容"},
            {"name": "source_module",  "dataType": ["text"],    "description": "来源模块 ID"},
            {"name": "category",       "dataType": ["text"],    "description": "类别: world_rule/cultivation/faction/..."},
            {"name": "sub_category",   "dataType": ["text"],    "description": "子类别"},
            {"name": "entity_name",    "dataType": ["text"],    "description": "实体名称"},
            {"name": "importance",     "dataType": ["text"],    "description": "重要性: critical/high/medium/low"},
            {"name": "project_id",     "dataType": ["text"],    "description": "项目 ID"},
            {"name": "version",        "dataType": ["int"],     "description": "版本号"},
        ],
        "vector_index_config": {
            "distance": "cosine",
            "ef": 256,
            "efConstruction": 128,
            "maxConnections": 64,
        },
    },

    "NovelFact": {
        "description": "章节事实数据（角色状态变化、事件、物品等）",
        "vectorizer": "none",
        "properties": [
            {"name": "content",        "dataType": ["text"],    "description": "事实内容"},
            {"name": "fact_type",      "dataType": ["text"],    "description": "事实类型"},
            {"name": "chapter",        "dataType": ["int"],     "description": "来源章节号"},
            {"name": "entities",       "dataType": ["text[]"],  "description": "涉及实体名称列表"},
            {"name": "importance",     "dataType": ["text"],    "description": "重要性"},
            {"name": "project_id",     "dataType": ["text"],    "description": "项目 ID"},
            {"name": "created_at",     "dataType": ["date"],    "description": "创建时间"},
        ],
        "vector_index_config": {
            "distance": "cosine",
            "ef": 256,
        },
    },

    "ChapterSegment": {
        "description": "章节内容片段（用于风格参考和上下文衔接）",
        "vectorizer": "none",
        "properties": [
            {"name": "content",        "dataType": ["text"],    "description": "片段内容"},
            {"name": "chapter",        "dataType": ["int"],     "description": "章节号"},
            {"name": "title",          "dataType": ["text"],    "description": "章节标题"},
            {"name": "segment_index",  "dataType": ["int"],     "description": "段落索引"},
            {"name": "char_count",     "dataType": ["int"],     "description": "字符数"},
            {"name": "project_id",     "dataType": ["text"],    "description": "项目 ID"},
        ],
        "vector_index_config": {
            "distance": "cosine",
        },
    },

    "ChapterSummary": {
        "description": "章节摘要",
        "vectorizer": "none",
        "properties": [
            {"name": "content",        "dataType": ["text"],    "description": "摘要内容"},
            {"name": "chapter",        "dataType": ["int"],     "description": "章节号"},
            {"name": "key_events",     "dataType": ["text[]"],  "description": "关键事件"},
            {"name": "project_id",     "dataType": ["text"],    "description": "项目 ID"},
        ],
    },
}
```

### 4.3 索引策略

| Collection | 预估数据量 | 索引类型 | HNSW 参数 |
|-----------|----------|---------|----------|
| NovelSetting | ≈140 条 | HNSW | ef=128, M=32 |
| NovelFact | ≈20,000 条 | HNSW | ef=256, M=64 |
| ChapterSegment | ≈10,000 条 | HNSW | ef=128, M=32 |
| ChapterSummary | ≈2,000 条 | HNSW | ef=128, M=32 |

---

## 5. 索引管理

### 5.1 数据入库 Pipeline

```
                 数据来源                    入库流程
              ┌───────────┐
              │M03 世界规则│──┐
              ├───────────┤  │
              │M04 修炼体系│──┤
              ├───────────┤  │
              │M05 金手指  │──┤    ┌──────────┐    ┌──────────┐    ┌──────────┐
              ├───────────┤  ├──→ │ Chunker  │──→ │ Embedder │──→ │ Indexer  │
              │M06 功法法宝│──┤    │(分块器)   │    │(嵌入器)   │    │(入库器)   │
              ├───────────┤  │    └──────────┘    └──────────┘    └──────────┘
              │M07 势力架构│──┤                                       │
              └───────────┘  │                                       ▼
              ┌───────────┐  │                                  ┌──────────┐
              │M14 事实提取│──┤                                  │ Weaviate │
              ├───────────┤  │                                  │ (向量库) │
              │M13 章节正文│──┘                                  └──────────┘
              └───────────┘
```

### 5.2 IndexManager 实现

```python
import weaviate
from typing import Optional

class IndexManager:
    """向量索引管理器"""

    def __init__(
        self,
        weaviate_client: weaviate.Client,
        embedding_service: EmbeddingService,
        chunkers: dict[str, object]
    ):
        self.client = weaviate_client
        self.embedder = embedding_service
        self.chunkers = chunkers

    # ─── 设定类入库（项目初始化时调用）─────────────────────

    async def index_settings(self, project_id: str, settings: dict) -> int:
        """
        将 M03-M07 的设定数据入库到 NovelSetting collection

        调用时机：项目初始化完成后（M01-M07 全部跑完）
        """
        all_chunks = []

        # 世界规则
        if "world_rules" in settings:
            all_chunks.extend(
                self.chunkers["setting"].chunk_world_rules(settings["world_rules"])
            )

        # 修炼体系
        if "cultivation_system" in settings:
            all_chunks.extend(
                self.chunkers["setting"].chunk_cultivation_system(settings["cultivation_system"])
            )

        # 势力
        for faction in settings.get("factions", []):
            all_chunks.extend(
                self.chunkers["setting"].chunk_faction(faction)
            )

        # 批量嵌入
        texts = [c.content for c in all_chunks]
        vectors = self.embedder.embed(texts)

        # 批量入库
        with self.client.batch as batch:
            for chunk, vector in zip(all_chunks, vectors):
                batch.add_data_object(
                    data_object={
                        "content": chunk.content,
                        "source_module": chunk.metadata["source_module"],
                        "category": chunk.metadata["category"],
                        "sub_category": chunk.metadata.get("sub_category", ""),
                        "entity_name": chunk.metadata.get("entity_name", ""),
                        "importance": chunk.metadata.get("importance", "medium"),
                        "project_id": project_id,
                        "version": chunk.metadata.get("version", 1),
                    },
                    class_name="NovelSetting",
                    vector=vector,
                )

        return len(all_chunks)

    # ─── 事实入库（每章生成后调用）─────────────────────────

    async def index_chapter_facts(
        self, project_id: str, chapter_number: int, facts: list[dict]
    ) -> int:
        """
        将 M14 提取的事实入库到 NovelFact collection

        调用时机：每章完成质量审核后
        """
        chunks = self.chunkers["fact"].chunk_chapter_facts(chapter_number, facts)
        texts = [c.content for c in chunks]
        vectors = self.embedder.embed(texts)

        with self.client.batch as batch:
            for chunk, vector in zip(chunks, vectors):
                batch.add_data_object(
                    data_object={
                        "content": chunk.content,
                        "fact_type": chunk.metadata["fact_type"],
                        "chapter": chapter_number,
                        "entities": chunk.metadata.get("entities", []),
                        "importance": chunk.metadata.get("importance", "medium"),
                        "project_id": project_id,
                    },
                    class_name="NovelFact",
                    vector=vector,
                )

        return len(chunks)

    # ─── 章节片段入库（每章生成后调用）─────────────────────

    async def index_chapter_content(
        self, project_id: str, chapter_number: int, title: str, content: str
    ) -> int:
        """
        将章节正文分段入库到 ChapterSegment collection

        调用时机：每章生成并通过审核后
        """
        chunks = self.chunkers["chapter"].chunk_chapter(
            chapter_number, title, content
        )
        texts = [c.content for c in chunks]
        vectors = self.embedder.embed(texts)

        with self.client.batch as batch:
            for chunk, vector in zip(chunks, vectors):
                batch.add_data_object(
                    data_object={
                        "content": chunk.content,
                        "chapter": chapter_number,
                        "title": title,
                        "segment_index": chunk.metadata["segment_index"],
                        "char_count": chunk.metadata["char_count"],
                        "project_id": project_id,
                    },
                    class_name="ChapterSegment",
                    vector=vector,
                )

        return len(chunks)

    # ─── 设定更新（设定变更时调用）─────────────────────────

    async def update_setting(
        self, project_id: str, category: str, entity_name: str, new_content: str
    ) -> None:
        """
        更新单条设定的向量（设定变更时调用）

        策略：delete + insert（向量库不支持原地更新向量）
        """
        # 1. 删除旧记录
        self.client.batch.delete_objects(
            class_name="NovelSetting",
            where={
                "operator": "And",
                "operands": [
                    {"path": ["project_id"], "operator": "Equal", "valueText": project_id},
                    {"path": ["category"], "operator": "Equal", "valueText": category},
                    {"path": ["entity_name"], "operator": "Equal", "valueText": entity_name},
                ]
            }
        )

        # 2. 插入新记录
        vector = self.embedder.embed_single(new_content)
        self.client.data_object.create(
            data_object={
                "content": new_content,
                "source_module": f"M0x",  # 根据 category 推断
                "category": category,
                "entity_name": entity_name,
                "importance": "high",
                "project_id": project_id,
                "version": 2,  # TODO: 从数据库获取真实版本
            },
            class_name="NovelSetting",
            vector=vector,
        )
```

---

## 6. 检索 Pipeline

### 6.1 检索协调器

```python
from dataclasses import dataclass

@dataclass
class RetrievalResult:
    """检索结果"""
    source: str              # "setting" | "fact" | "chapter" | "summary"
    content: str             # 内容
    score: float             # 相似度分数 (0-1)
    metadata: dict           # 元数据

class RetrievalCoordinator:
    """
    检索协调器 — 统一调度四种存储的检索

    根据章节规格中的 retrievalKeys 和涉及角色/地点，
    向不同存储发起检索并汇总结果。
    """

    def __init__(
        self,
        weaviate_client: weaviate.Client,
        embedding_service: EmbeddingService,
        pg_session,           # SQLAlchemy session
        redis_client,         # Redis client
    ):
        self.weaviate = weaviate_client
        self.embedder = embedding_service
        self.pg = pg_session
        self.redis = redis_client

    async def retrieve_for_chapter(
        self,
        project_id: str,
        chapter_spec: dict,
        config: RetrievalConfig
    ) -> dict[str, list[RetrievalResult]]:
        """
        为章节生成检索全部所需上下文

        Returns:
            {
                "settings": [...],      # 相关设定
                "facts": [...],         # 相关事实
                "characters": [...],    # 角色状态快照
                "summaries": [...],     # 前文摘要
                "style_reference": ..., # 风格参考片段
            }
        """
        results = {}

        # ═══ 1. 检索相关设定（从向量库 NovelSetting）═══
        retrieval_keys = chapter_spec.get("retrievalKeys", [])
        involved_entities = (
            chapter_spec.get("contentRequirements", {}).get("involvedCharacters", [])
            + chapter_spec.get("contentRequirements", {}).get("sceneLocations", [])
        )

        settings = await self._retrieve_settings(
            project_id=project_id,
            queries=retrieval_keys + involved_entities,
            top_k=config.settings_top_k,          # 默认 10
            min_score=config.settings_min_score,   # 默认 0.5
        )
        results["settings"] = settings

        # ═══ 2. 检索相关事实（从向量库 NovelFact）═══
        facts = await self._retrieve_facts(
            project_id=project_id,
            queries=retrieval_keys + involved_entities,
            chapter_range=(
                max(1, chapter_spec["chapterNumber"] - 100),
                chapter_spec["chapterNumber"] - 1
            ),
            top_k=config.facts_top_k,             # 默认 15
            min_score=config.facts_min_score,      # 默认 0.4
        )
        results["facts"] = facts

        # ═══ 3. 获取角色状态快照（从关系数据库）═══
        characters = await self._get_character_states(
            project_id=project_id,
            character_names=chapter_spec.get(
                "contentRequirements", {}
            ).get("involvedCharacters", []),
        )
        results["characters"] = characters

        # ═══ 4. 获取前文摘要（从 Redis 缓存）═══
        summaries = await self._get_rolling_summaries(
            project_id=project_id,
            current_chapter=chapter_spec["chapterNumber"],
            count=config.summary_count,  # 默认 5
        )
        results["summaries"] = summaries

        # ═══ 5. 检索风格参考（从向量库 ChapterSegment）═══
        if config.enable_style_reference:
            style_ref = await self._retrieve_style_reference(
                project_id=project_id,
                chapter_spec=chapter_spec,
                top_k=1,
            )
            results["style_reference"] = style_ref

        return results

    # ─── 私有方法 ────────────────────────────────────────

    async def _retrieve_settings(
        self,
        project_id: str,
        queries: list[str],
        top_k: int = 10,
        min_score: float = 0.5,
    ) -> list[RetrievalResult]:
        """从 NovelSetting 检索相关设定"""
        if not queries:
            return []

        # 合并所有查询为一个语义查询
        combined_query = "；".join(queries)
        query_vector = self.embedder.embed_single(combined_query)

        result = (
            self.weaviate.query
            .get("NovelSetting", [
                "content", "source_module", "category",
                "entity_name", "importance"
            ])
            .with_near_vector({"vector": query_vector, "certainty": min_score})
            .with_where({
                "path": ["project_id"],
                "operator": "Equal",
                "valueText": project_id,
            })
            .with_limit(top_k)
            .with_additional(["certainty"])
            .do()
        )

        return [
            RetrievalResult(
                source="setting",
                content=item["content"],
                score=item["_additional"]["certainty"],
                metadata={k: v for k, v in item.items() if k != "content" and k != "_additional"},
            )
            for item in result["data"]["Get"]["NovelSetting"]
        ]

    async def _retrieve_facts(
        self,
        project_id: str,
        queries: list[str],
        chapter_range: tuple[int, int],
        top_k: int = 15,
        min_score: float = 0.4,
    ) -> list[RetrievalResult]:
        """
        从 NovelFact 检索相关事实

        策略：语义检索 + 章节范围过滤 + importance 加权
        """
        if not queries:
            return []

        combined_query = "；".join(queries)
        query_vector = self.embedder.embed_single(combined_query)

        result = (
            self.weaviate.query
            .get("NovelFact", [
                "content", "fact_type", "chapter", "entities", "importance"
            ])
            .with_near_vector({"vector": query_vector, "certainty": min_score})
            .with_where({
                "operator": "And",
                "operands": [
                    {"path": ["project_id"], "operator": "Equal", "valueText": project_id},
                    {"path": ["chapter"], "operator": "GreaterThanEqual", "valueInt": chapter_range[0]},
                    {"path": ["chapter"], "operator": "LessThanEqual", "valueInt": chapter_range[1]},
                ]
            })
            .with_limit(top_k * 2)  # 多取一些，后续按 importance 排序裁剪
            .with_additional(["certainty"])
            .do()
        )

        items = result["data"]["Get"]["NovelFact"]

        # importance 加权排序
        importance_bonus = {"critical": 0.2, "high": 0.1, "medium": 0, "low": -0.1}
        scored = []
        for item in items:
            base_score = item["_additional"]["certainty"]
            bonus = importance_bonus.get(item.get("importance", "medium"), 0)
            scored.append((item, base_score + bonus))

        scored.sort(key=lambda x: x[1], reverse=True)

        return [
            RetrievalResult(
                source="fact",
                content=item["content"],
                score=score,
                metadata={
                    "fact_type": item.get("fact_type"),
                    "chapter": item.get("chapter"),
                    "entities": item.get("entities", []),
                },
            )
            for item, score in scored[:top_k]
        ]

    async def _get_character_states(
        self,
        project_id: str,
        character_names: list[str],
    ) -> list[RetrievalResult]:
        """从 PostgreSQL 获取角色最新状态"""
        if not character_names:
            return []

        # SQL 查询 character_state 表
        query = """
            SELECT name, realm, sub_realm, location, health_status,
                   current_goals, mental_state, relationships,
                   techniques, items, last_appeared_chapter
            FROM character_state
            WHERE project_id = :project_id
              AND name = ANY(:names)
            ORDER BY updated_at DESC
        """
        rows = self.pg.execute(query, {
            "project_id": project_id,
            "names": character_names,
        }).fetchall()

        return [
            RetrievalResult(
                source="character",
                content=self._format_character_state(row),
                score=1.0,  # 精确查询，分数固定为 1
                metadata={"name": row.name, "chapter": row.last_appeared_chapter},
            )
            for row in rows
        ]

    async def _get_rolling_summaries(
        self,
        project_id: str,
        current_chapter: int,
        count: int = 5,
    ) -> list[RetrievalResult]:
        """从 Redis 获取最近 N 章摘要"""
        summaries = []
        for ch in range(max(1, current_chapter - count), current_chapter):
            key = f"summary:{project_id}:ch{ch}"
            cached = self.redis.get(key)
            if cached:
                summaries.append(RetrievalResult(
                    source="summary",
                    content=cached.decode(),
                    score=1.0,
                    metadata={"chapter": ch},
                ))
        return summaries

    async def _retrieve_style_reference(
        self,
        project_id: str,
        chapter_spec: dict,
        top_k: int = 1,
    ) -> list[RetrievalResult]:
        """从 ChapterSegment 检索风格最相似的片段"""
        # 用章节规格的主要描述做语义查询
        query_text = f"{chapter_spec.get('mainConflict', '')} {chapter_spec.get('title', '')}"
        query_vector = self.embedder.embed_single(query_text)

        result = (
            self.weaviate.query
            .get("ChapterSegment", ["content", "chapter", "title"])
            .with_near_vector({"vector": query_vector, "certainty": 0.5})
            .with_where({
                "path": ["project_id"],
                "operator": "Equal",
                "valueText": project_id,
            })
            .with_limit(top_k)
            .with_additional(["certainty"])
            .do()
        )

        return [
            RetrievalResult(
                source="style_reference",
                content=item["content"],
                score=item["_additional"]["certainty"],
                metadata={"chapter": item.get("chapter")},
            )
            for item in result["data"]["Get"]["ChapterSegment"]
        ]

    def _format_character_state(self, row) -> str:
        """将数据库行格式化为可读文本"""
        return (
            f"角色：{row.name}\n"
            f"境界：{row.realm} · {row.sub_realm}\n"
            f"位置：{row.location}\n"
            f"状态：{row.health_status}\n"
            f"目标：{row.current_goals}\n"
            f"心理：{row.mental_state}"
        )


@dataclass
class RetrievalConfig:
    """检索配置"""
    settings_top_k: int = 10
    settings_min_score: float = 0.5
    facts_top_k: int = 15
    facts_min_score: float = 0.4
    summary_count: int = 5
    enable_style_reference: bool = True
```

### 6.2 混合检索策略

对于关键查询（如角色名、地名、功法名），纯向量检索可能不够精确。采用**混合检索**：

```python
class HybridRetriever:
    """混合检索器 — 向量 + BM25 关键词"""

    async def retrieve(
        self,
        collection: str,
        query: str,
        project_id: str,
        top_k: int = 10,
        alpha: float = 0.7,  # 向量权重（0=纯BM25, 1=纯向量）
    ) -> list[RetrievalResult]:
        """
        Weaviate 原生混合搜索

        alpha=0.7 表示 70% 向量 + 30% BM25 权重
        """
        result = (
            self.weaviate.query
            .get(collection, ["content", "source_module", "category", "entity_name"])
            .with_hybrid(query=query, alpha=alpha)
            .with_where({
                "path": ["project_id"],
                "operator": "Equal",
                "valueText": project_id,
            })
            .with_limit(top_k)
            .with_additional(["score"])
            .do()
        )

        return [
            RetrievalResult(
                source=collection.lower(),
                content=item["content"],
                score=item["_additional"]["score"],
                metadata={k: v for k, v in item.items() if k not in ("content", "_additional")},
            )
            for item in result["data"]["Get"][collection]
        ]
```

**混合检索使用场景**：

| 场景 | alpha 值 | 原因 |
|------|---------|------|
| 角色名精确查找 | 0.3（偏 BM25） | 名字是精确匹配 |
| 地名查找 | 0.3 | 同上 |
| 功法/法宝名称 | 0.4 | 名称 + 语义 |
| 剧情/设定语义 | 0.8（偏向量） | 需要语义理解 |
| 默认 | 0.7 | 平衡 |

---

## 7. 上下文组装策略

### 7.1 组装器

检索完成后，需要将结果按优先级组装进 prompt 的上下文层：

```python
class ContextAssembler:
    """
    上下文组装器 — 将检索结果按优先级组装为 prompt 上下文

    职责：
    1. 去重（同一设定被多次检索到）
    2. 按优先级排序
    3. 按 token 预算裁剪
    4. 格式化为 prompt 文本
    """

    def __init__(self, token_counter: TokenCounter):
        self.counter = token_counter

    def assemble(
        self,
        retrieval_results: dict[str, list[RetrievalResult]],
        token_budget: int = 3000,
    ) -> dict:
        """
        组装上下文，返回可直接注入 Prompt Builder 的 context dict

        优先级（从高到低）：
        1. 角色状态快照 — 直接影响人物言行
        2. 相关设定（critical/high） — 世界规则约束
        3. 伏笔指令 — 必须执行
        4. 前文摘要 — 保持连贯
        5. 相关事实 — 一致性参考
        6. 风格参考 — 锦上添花
        """
        context = {}
        remaining = token_budget

        # 优先级 1：角色状态快照
        characters = retrieval_results.get("characters", [])
        if characters:
            char_text = "\n\n".join(r.content for r in characters)
            char_tokens = self.counter.count(char_text)
            if char_tokens <= remaining:
                context["character_snapshots"] = [
                    self._parse_character(r) for r in characters
                ]
                remaining -= char_tokens

        # 优先级 2：高重要度设定
        settings = retrieval_results.get("settings", [])
        critical_settings = [s for s in settings if s.metadata.get("importance") in ("critical", "high")]
        other_settings = [s for s in settings if s.metadata.get("importance") not in ("critical", "high")]

        if critical_settings:
            text = "\n".join(f"[{s.metadata.get('source_module', '')}] {s.content}" for s in critical_settings)
            tokens = self.counter.count(text)
            if tokens <= remaining:
                context["retrieved_facts"] = context.get("retrieved_facts", []) + [
                    {"source_module": s.metadata.get("source_module", ""), "content": s.content}
                    for s in critical_settings
                ]
                remaining -= tokens

        # 优先级 3：前文摘要
        summaries = retrieval_results.get("summaries", [])
        if summaries:
            context["rolling_summaries"] = []
            for s in summaries:
                s_tokens = self.counter.count(s.content)
                if s_tokens <= remaining:
                    context["rolling_summaries"].append({
                        "chapter_number": s.metadata.get("chapter"),
                        "text": s.content,
                    })
                    remaining -= s_tokens

        # 优先级 4：相关事实
        facts = retrieval_results.get("facts", [])
        if facts:
            context.setdefault("retrieved_facts", [])
            for f in facts:
                f_tokens = self.counter.count(f.content)
                if f_tokens <= remaining:
                    context["retrieved_facts"].append({
                        "source_module": "M14",
                        "chapter": f.metadata.get("chapter"),
                        "content": f.content,
                    })
                    remaining -= f_tokens

        # 优先级 5：普通设定
        for s in other_settings:
            s_tokens = self.counter.count(s.content)
            if s_tokens <= remaining:
                context.setdefault("retrieved_facts", []).append({
                    "source_module": s.metadata.get("source_module", ""),
                    "content": s.content,
                })
                remaining -= s_tokens

        # 优先级 6：风格参考
        style = retrieval_results.get("style_reference", [])
        if style and remaining > 200:
            ref = style[0]
            ref_tokens = self.counter.count(ref.content)
            if ref_tokens <= remaining:
                context["few_shot_example"] = ref.content
                remaining -= ref_tokens

        context["_token_usage"] = token_budget - remaining
        return context

    def _parse_character(self, result: RetrievalResult) -> dict:
        """将角色文本解析为结构化 dict"""
        lines = result.content.strip().split("\n")
        char = {"name": result.metadata.get("name", "")}
        for line in lines:
            if "：" in line:
                key, val = line.split("：", 1)
                key = key.strip()
                mapping = {
                    "境界": "realm", "位置": "location",
                    "状态": "health_status", "目标": "current_goals",
                    "心理": "mental_state",
                }
                if key in mapping:
                    char[mapping[key]] = val.strip()
        return char
```

### 7.2 上下文预算分配

单章生成时，上下文层总预算 ≈ 3000 tokens，分配如下：

| 内容 | 预算占比 | ≈ Tokens | 说明 |
|------|---------|---------|------|
| 角色状态快照 | 25% | 750 | 3-5个角色，每个约150-250 tokens |
| 高重要度设定 | 20% | 600 | 5-8条设定 |
| 前文摘要 | 20% | 600 | 最近5章摘要 |
| 相关事实 | 20% | 600 | 10-15条事实 |
| 普通设定 | 10% | 300 | 2-3条补充设定 |
| 风格参考 | 5% | 150 | 一段参考文字 |

### 7.3 三级记忆架构与长期一致性管理

> **设计目标**：保证 2000 章（600万字）规模下事实库不膨胀失控、检索 recall 不退化。

#### 问题分析

随着章节增长，事实库条目线性增长（≈10 条/章），到第 2000 章时：
- 事实库 ≈ 20,000 条，语义检索的 recall 将急剧下降
- "找不到相关事实"比"找错事实"更致命 — 会导致静默的设定冲突
- 不加管理时，大量过时事实（已被后续覆盖的角色状态）会干扰检索

#### 三级记忆分层

```
┌─────────────────────────────────────────────────────────────────────┐
│  Level-1: 硬约束层（≈800 tokens，每次 Prompt 强制注入）              │
│  ├─ 世界铁律：M03 禁止事项，约10条 ≈300 tokens                      │
│  ├─ 修炼境界速查表：M04 大境界列表+当前主角境界 ≈200 tokens          │
│  └─ 主角当前状态快照：境界/位置/持有物/关系 ≈300 tokens              │
│  → 存储：内存常驻（Redis / 进程级缓存）                              │
│  → 更新频率：世界铁律基本不变；主角快照每章更新                      │
├─────────────────────────────────────────────────────────────────────┤
│  Level-2: 热区缓存（≈1500 tokens，按需注入）                        │
│  ├─ 滚动窗口事实库：最近 50 章的完整事实（FIFO 淘汰）                │
│  ├─ 当前卷大纲 + 下 3 章规格 ≈500 tokens                            │
│  └─ 活跃角色状态表：最近 10 章出现过的角色快照                       │
│  → 存储：Redis 缓存 + PostgreSQL                                    │
│  → 更新频率：每章更新                                                │
├─────────────────────────────────────────────────────────────────────┤
│  Level-3: 冷区检索（按需 RAG，仅查询时触发）                        │
│  ├─ 全量事实向量库：历史所有事实的语义检索                           │
│  ├─ 角色全历史：按角色 ID 精确 SQL 查询（非向量检索）                │
│  └─ 伏笔库：按伏笔 ID 精确查询                                      │
│  → 存储：Weaviate / pgvector + PostgreSQL                           │
│  → 触发条件：当 L1+L2 不足以回答当前章需求时                        │
└─────────────────────────────────────────────────────────────────────┘
```

#### 事实生命周期管理

为防止事实库无限膨胀，引入以下管理策略：

**策略一：事实衰减（Fact Decay）**

```python
class FactDecayManager:
    """事实衰减管理器 — 每 100 章触发一次归档"""

    async def archive_resolved_facts(
        self, project_id: str, current_chapter: int
    ) -> int:
        """
        将已过时/已解决的事实标记为 archived，不再参与检索。

        规则：
        1. 角色状态类事实：如果同一角色有更新的状态记录，旧记录归档
        2. 位置变化类事实：仅保留最新位置
        3. 事件类事实：100 章前且已无后续引用的事件归档
        """
        archived_count = 0

        # 1. 归档被覆盖的角色状态事实
        archived_count += await self._archive_superseded_facts(
            project_id, fact_type='character_realm_change'
        )
        archived_count += await self._archive_superseded_facts(
            project_id, fact_type='character_location'
        )

        # 2. 归档远期无引用事件
        archived_count += await self._archive_old_events(
            project_id,
            older_than_chapter=current_chapter - 200,
            exclude_linked_to_foreshadowing=True
        )

        return archived_count

    async def _archive_superseded_facts(
        self, project_id: str, fact_type: str
    ) -> int:
        """归档已被新记录覆盖的旧事实"""
        query = """
            UPDATE fact_store SET is_active = FALSE
            WHERE project_id = :pid
              AND fact_type = :ftype
              AND is_active = TRUE
              AND id NOT IN (
                  SELECT DISTINCT ON (entities[1])
                      id FROM fact_store
                  WHERE project_id = :pid
                    AND fact_type = :ftype
                    AND is_active = TRUE
                  ORDER BY entities[1], chapter DESC
              )
        """
        result = await self.db.execute(query, {"pid": project_id, "ftype": fact_type})
        return result.rowcount
```

**策略二：事实合并（Fact Merge）**

```python
class FactMerger:
    """事实合并器 — 将同一实体的多条事实合并为最新快照"""

    async def merge_character_facts(
        self, project_id: str, character_name: str
    ) -> dict:
        """
        将某角色散落在多章的事实合并为一条综合快照。

        例：角色"萧炎"在 Ch.50 炼气、Ch.150 筑基、Ch.300 金丹
        合并结果：当前境界=金丹，历史境界=[炼气@50, 筑基@150, 金丹@300]
        """
        facts = await self.db.fetch_all(
            """SELECT * FROM fact_store
               WHERE project_id = :pid
                 AND :name = ANY(entities)
                 AND is_active = TRUE
               ORDER BY chapter ASC""",
            {"pid": project_id, "name": character_name}
        )

        merged = {
            "name": character_name,
            "current_realm": None,
            "current_location": None,
            "realm_history": [],
            "key_events": [],
            "relationships": {},
        }

        for fact in facts:
            if fact.fact_type == 'character_realm_change':
                merged["current_realm"] = fact.content
                merged["realm_history"].append({
                    "chapter": fact.chapter,
                    "realm": fact.content
                })
            elif fact.fact_type == 'character_location':
                merged["current_location"] = fact.content
            elif fact.fact_type == 'character_relationship':
                # 解析关系变化
                merged["relationships"].update(
                    self._parse_relationship(fact.content)
                )
            elif fact.fact_type == 'event':
                merged["key_events"].append({
                    "chapter": fact.chapter,
                    "event": fact.content
                })

        return merged
```

**策略三：结构化查询优先**

| 查询类型 | 走向量检索？ | 推荐方式 | 理由 |
|---------|------------|---------|------|
| 角色当前境界 | ❌ | `SELECT realm FROM character_state WHERE name = ?` | 精确匹配，不需要语义理解 |
| 角色是否已死 | ❌ | `SELECT health_status FROM character_state WHERE name = ?` | 同上 |
| 角色已学功法 | ❌ | `SELECT techniques FROM character_state WHERE name = ?` | 列表匹配 |
| 伏笔当前状态 | ❌ | `SELECT * FROM foreshadowing WHERE id = ?` | ID 精确查询 |
| 势力关系 | ❌ | `SELECT relationships FROM character_state` | JSON 查询 |
| 相关剧情/设定 | ✅ | 向量语义检索 | 需要理解语义相似性 |
| 风格参考片段 | ✅ | 向量语义检索 | 需要找相似文风 |

> **原则**：能用 SQL 精确查的绝不走向量检索。向量检索仅用于"模糊语义匹配"场景。

**策略四：百章全量校验**

每 100 章触发一次全量一致性校验：

```python
class MilestoneValidator:
    """里程碑校验器 — 每 100 章执行全量一致性扫描"""

    async def validate_milestone(
        self, project_id: str, milestone_chapter: int
    ) -> MilestoneReport:
        """
        全量校验流程：
        1. 归档过时事实（FactDecayManager）
        2. 合并角色事实快照（FactMerger）
        3. 重新生成阶段摘要（SummaryService L3）
        4. 扫描该 100 章所有事实与设定库的冲突
        5. 输出校验报告 + 修复建议
        """
        start = max(1, milestone_chapter - 99)

        # 1. 事实归档
        archived = await self.decay_manager.archive_resolved_facts(
            project_id, milestone_chapter
        )

        # 2. 角色快照合并
        characters = await self.db.fetch_character_names(project_id)
        for char in characters:
            await self.merger.merge_character_facts(project_id, char)

        # 3. 阶段摘要
        await self.summary_service.generate_milestone_summary(
            project_id, milestone_chapter
        )

        # 4. 全量冲突扫描
        conflicts = await self._scan_all_conflicts(
            project_id, start, milestone_chapter
        )

        # 5. 生成报告
        return MilestoneReport(
            milestone=milestone_chapter,
            facts_archived=archived,
            active_facts=await self._count_active_facts(project_id),
            conflicts=conflicts,
            recommendations=self._generate_recommendations(conflicts),
        )
```

#### 预估效果

| 指标 | 无管理 | 有三级记忆管理 |
|------|--------|---------------|
| 活跃事实条目（@Ch.2000） | ≈20,000 | ≈2,000-3,000 |
| 向量检索 recall（@Ch.2000） | ≈50-60% | ≈85-92% |
| 单次检索延迟 | ≈100ms | ≈30ms（活跃集更小） |
| 每 100 章校验成本 | — | ≈$0.005 |

---

## 8. 滚动摘要机制

### 8.1 设计目标

为 LLM 提供"记忆"——在不注入全量历史内容的前提下保持上下文连贯。

### 8.2 三级摘要体系

```
┌─────────────────────────────────────────────────────────────┐
│  L1: 章节摘要（每章 1 条，≈50-80字）                        │
│  → 存入 Redis 缓存 + Weaviate ChapterSummary               │
│  → 保留全部 2000 条                                         │
│  → 最近 N=5 章的 L1 摘要直接注入 prompt                     │
├─────────────────────────────────────────────────────────────┤
│  L2: 卷摘要（每卷 1 条，≈200-300字）                        │
│  → 存入 PostgreSQL                                          │
│  → 当跨卷时注入当前卷和前一卷的 L2 摘要                     │
├─────────────────────────────────────────────────────────────┤
│  L3: 阶段摘要（每 100 章 1 条，≈500字）                     │
│  → 存入 PostgreSQL                                          │
│  → 每 100 章自动生成，作为全量校验的基线                     │
└─────────────────────────────────────────────────────────────┘
```

### 8.3 摘要生成

```python
class SummaryService:
    """摘要生成与管理服务"""

    def __init__(
        self,
        llm_client,
        redis_client,
        pg_session,
        weaviate_client,
        embedding_service: EmbeddingService,
    ):
        self.llm = llm_client
        self.redis = redis_client
        self.pg = pg_session
        self.weaviate = weaviate_client
        self.embedder = embedding_service

    # ─── L1: 章节摘要 ───────────────────────────────────

    async def generate_chapter_summary(
        self,
        project_id: str,
        chapter_number: int,
        content: str,
        metadata: dict,
    ) -> str:
        """
        生成章节摘要（≈50-80字）

        调用时机：每章生成并通过审核后
        """
        prompt = f"""
请用50-80字概括以下章节的核心内容。
只输出摘要文字，不输出其他内容。
重点记录：关键事件、角色状态变化、伏笔动作。

## 第{chapter_number}章正文
{content[:2000]}

## 本章元信息
- 主要情绪：{', '.join(metadata.get('emotions', []))}
- 冲突：{', '.join(metadata.get('conflicts', []))}
- 伏笔埋设：{', '.join(metadata.get('foreshadowing', {}).get('plant', []))}
- 伏笔回收：{', '.join(metadata.get('foreshadowing', {}).get('resolve', []))}
"""
        summary = await self.llm.complete(prompt, temperature=0.3, max_tokens=200)

        # 存入 Redis（热缓存）
        key = f"summary:{project_id}:ch{chapter_number}"
        self.redis.set(key, summary, ex=86400 * 30)  # 30 天过期

        # 存入 Weaviate（语义检索）
        vector = self.embedder.embed_single(summary)
        self.weaviate.data_object.create(
            data_object={
                "content": summary,
                "chapter": chapter_number,
                "key_events": metadata.get("conflicts", []),
                "project_id": project_id,
            },
            class_name="ChapterSummary",
            vector=vector,
        )

        return summary

    # ─── L2: 卷摘要 ─────────────────────────────────────

    async def generate_volume_summary(
        self,
        project_id: str,
        volume_number: int,
        chapter_range: tuple[int, int],
    ) -> str:
        """
        生成卷摘要（≈200-300字）

        调用时机：一卷完结后
        """
        # 收集该卷所有章节摘要
        chapter_summaries = []
        for ch in range(chapter_range[0], chapter_range[1] + 1):
            key = f"summary:{project_id}:ch{ch}"
            s = self.redis.get(key)
            if s:
                chapter_summaries.append(f"第{ch}章：{s.decode()}")

        prompt = f"""
请用200-300字概括以下分卷的核心剧情。
包含：主要事件、角色发展、势力变化、遗留问题。

## 第{volume_number}卷 章节摘要

{chr(10).join(chapter_summaries)}
"""
        summary = await self.llm.complete(prompt, temperature=0.3, max_tokens=500)

        # 存入 PostgreSQL
        self.pg.execute(
            """INSERT INTO volume_summary (project_id, volume_number, content, chapter_start, chapter_end)
               VALUES (:pid, :vol, :content, :start, :end)""",
            {"pid": project_id, "vol": volume_number, "content": summary,
             "start": chapter_range[0], "end": chapter_range[1]},
        )
        self.pg.commit()
        return summary

    # ─── L3: 阶段摘要 ────────────────────────────────────

    async def generate_milestone_summary(
        self,
        project_id: str,
        chapter_milestone: int,
    ) -> str:
        """
        生成阶段摘要（≈500字，每100章触发一次）

        调用时机：每 100 章自动生成
        包含：全局进展、角色状态汇总、伏笔总览、一致性基线
        """
        start = max(1, chapter_milestone - 99)
        end = chapter_milestone

        # 收集摘要
        summaries = []
        for ch in range(start, end + 1):
            key = f"summary:{project_id}:ch{ch}"
            s = self.redis.get(key)
            if s:
                summaries.append(f"Ch.{ch}: {s.decode()}")

        prompt = f"""
请用约500字对第{start}-{end}章进行阶段性总结。

## 要求
1. 主线进展（核心冲突推进到哪一步）
2. 主要角色状态变化汇总
3. 势力格局变化
4. 未解决的伏笔和悬念
5. 当前剧情走向评估

## 章节摘要
{chr(10).join(summaries)}
"""
        summary = await self.llm.complete(prompt, temperature=0.3, max_tokens=800)

        self.pg.execute(
            """INSERT INTO milestone_summary (project_id, milestone_chapter, content, chapter_start, chapter_end)
               VALUES (:pid, :milestone, :content, :start, :end)""",
            {"pid": project_id, "milestone": chapter_milestone,
             "content": summary, "start": start, "end": end},
        )
        self.pg.commit()
        return summary
```

### 8.4 摘要注入策略

| 场景 | 注入内容 | Token 预估 |
|------|---------|-----------|
| **普通章节** | 最近 5 章的 L1 摘要 | ≈400 |
| **卷首章** | 前一卷 L2 摘要 + 最近 3 章 L1 摘要 | ≈500 |
| **里程碑章（每100章）** | 最近 L3 阶段摘要 + 最近 3 章 L1 | ≈700 |
| **关键剧情章** | 相关 L2 卷摘要 + L1 摘要 + 额外 RAG 事实 | ≈800 |

---

## 9. 事实库（Fact Store）设计

### 9.1 PostgreSQL 表结构

```sql
-- ═══ 事实记录表（append-only）═══
CREATE TABLE fact_store (
    id          BIGSERIAL PRIMARY KEY,
    project_id  VARCHAR(64) NOT NULL,
    chapter     INT NOT NULL,               -- 来源章节
    fact_type   VARCHAR(32) NOT NULL,        -- 事实类型
    content     TEXT NOT NULL,               -- 事实内容
    entities    TEXT[] DEFAULT '{}',          -- 涉及实体名称
    importance  VARCHAR(16) DEFAULT 'medium', -- critical/high/medium/low
    supersedes  BIGINT REFERENCES fact_store(id), -- 被此记录覆盖的旧记录
    is_active   BOOLEAN DEFAULT TRUE,        -- 是否为当前有效记录
    created_at  TIMESTAMPTZ DEFAULT NOW(),

    -- 索引
    CONSTRAINT fact_type_check CHECK (fact_type IN (
        'character_realm_change', 'character_location', 'character_relationship',
        'character_death', 'new_item', 'new_location', 'event', 'new_technique'
    ))
);

CREATE INDEX idx_fact_project ON fact_store (project_id);
CREATE INDEX idx_fact_chapter ON fact_store (project_id, chapter);
CREATE INDEX idx_fact_type ON fact_store (project_id, fact_type);
CREATE INDEX idx_fact_entities ON fact_store USING GIN (entities);
CREATE INDEX idx_fact_active ON fact_store (project_id, is_active) WHERE is_active = TRUE;

-- ═══ 角色状态表（可变，随章节更新）═══
CREATE TABLE character_state (
    id                  BIGSERIAL PRIMARY KEY,
    project_id          VARCHAR(64) NOT NULL,
    name                VARCHAR(128) NOT NULL,
    role                VARCHAR(32),             -- protagonist/antagonist/supporting/minor
    realm               VARCHAR(64),             -- 当前大境界
    sub_realm           VARCHAR(32),             -- 当前小境界
    location            VARCHAR(256),            -- 当前位置
    health_status       VARCHAR(32) DEFAULT 'healthy',  -- healthy/injured/critical/dead
    current_goals       TEXT,                    -- 当前目标
    mental_state        VARCHAR(256),            -- 心理状态
    relationships       JSONB DEFAULT '{}',      -- {"角色名": "关系类型"}
    techniques          TEXT[] DEFAULT '{}',     -- 已学功法
    items               TEXT[] DEFAULT '{}',     -- 持有物品
    last_appeared_chapter INT,
    updated_at          TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE (project_id, name)
);

CREATE INDEX idx_char_project ON character_state (project_id);
CREATE INDEX idx_char_name ON character_state (project_id, name);

-- ═══ 角色状态变更历史 ═══
CREATE TABLE character_state_history (
    id              BIGSERIAL PRIMARY KEY,
    project_id      VARCHAR(64) NOT NULL,
    character_name  VARCHAR(128) NOT NULL,
    chapter         INT NOT NULL,
    field_changed   VARCHAR(64) NOT NULL,     -- 变更字段
    old_value       TEXT,
    new_value       TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_char_hist ON character_state_history (project_id, character_name, chapter);

-- ═══ 伏笔状态表 ═══
CREATE TABLE foreshadowing (
    id                      VARCHAR(32) PRIMARY KEY,  -- F-001, F-002, ...
    project_id              VARCHAR(64) NOT NULL,
    content                 TEXT NOT NULL,
    status                  VARCHAR(16) DEFAULT 'pending',  -- pending/planted/hinted/resolved
    planted_at_chapter      INT,
    planned_resolve_chapter INT,
    actual_resolve_chapter  INT,
    hint_chapters           INT[] DEFAULT '{}',
    impact                  VARCHAR(16) DEFAULT 'medium',
    cross_volume            BOOLEAN DEFAULT FALSE,
    created_at              TIMESTAMPTZ DEFAULT NOW(),
    updated_at              TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_foreshadow_project ON foreshadowing (project_id);
CREATE INDEX idx_foreshadow_status ON foreshadowing (project_id, status);

-- ═══ 章节摘要表 ═══
CREATE TABLE chapter_summary (
    id          BIGSERIAL PRIMARY KEY,
    project_id  VARCHAR(64) NOT NULL,
    chapter     INT NOT NULL,
    content     TEXT NOT NULL,
    key_events  TEXT[] DEFAULT '{}',
    created_at  TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE (project_id, chapter)
);

-- ═══ 卷摘要表 ═══
CREATE TABLE volume_summary (
    id              BIGSERIAL PRIMARY KEY,
    project_id      VARCHAR(64) NOT NULL,
    volume_number   INT NOT NULL,
    content         TEXT NOT NULL,
    chapter_start   INT NOT NULL,
    chapter_end     INT NOT NULL,
    created_at      TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE (project_id, volume_number)
);

-- ═══ 里程碑摘要表 ═══
CREATE TABLE milestone_summary (
    id                  BIGSERIAL PRIMARY KEY,
    project_id          VARCHAR(64) NOT NULL,
    milestone_chapter   INT NOT NULL,
    content             TEXT NOT NULL,
    chapter_start       INT NOT NULL,
    chapter_end         INT NOT NULL,
    created_at          TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE (project_id, milestone_chapter)
);
```

### 9.2 事实库操作规范

| 操作 | 说明 | 实现方式 |
|------|------|---------|
| **新增事实** | 每章审核后自动提取并写入 | INSERT 新记录 |
| **修正事实** | 发现错误时修正 | INSERT 新记录 + 标记旧记录 `is_active=FALSE` + 设置 `supersedes` |
| **查询事实** | 获取某实体的当前有效事实 | `WHERE is_active = TRUE AND entities @> ARRAY['角色名']` |
| **回溯** | 查看某章之前的事实状态 | `WHERE chapter <= X AND is_active = TRUE` |

---

## 10. 性能与成本

### 10.1 检索延迟预估

| 操作 | 数据量 | 预估延迟 | 说明 |
|------|--------|---------|------|
| 向量检索 (NovelSetting) | 140 条 | < 10ms | 数据量小 |
| 向量检索 (NovelFact) | 20,000 条 | < 50ms | HNSW 索引 |
| 向量检索 (ChapterSegment) | 10,000 条 | < 30ms | HNSW 索引 |
| 角色状态查询 (PG) | 30 角色 | < 5ms | 索引查询 |
| 摘要获取 (Redis) | 5 条 | < 2ms | 内存缓存 |
| **单章全套检索总延迟** | | **< 100ms** | 并行执行 |

### 10.2 存储成本

| 存储 | 数据量（2000章） | 存储占用 | 月成本 |
|------|-----------------|---------|--------|
| Weaviate（自托管） | ≈32K 向量 × 1024维 | ≈130MB | 服务器成本分摊 |
| PostgreSQL | ≈50万行 | ≈500MB | ≈$0（自托管） |
| Redis | ≈2000 条摘要 | ≈1MB | ≈$0 |
| S3/本地 | ≈2000 章全文 | ≈20MB | ≈$0.01 |

> ✅ RAG 系统的存储和检索成本极低，不是瓶颈。

### 10.3 每 100 章全量校验

每 100 章触发一次全量一致性校验：

```
1. 重新生成阶段摘要 (L3)                    ≈ 800 tokens → $0.0005
2. 扫描该 100 章所有事实冲突                  ≈ 5000 tokens × 10 批次 → $0.003
3. 生成一致性报告                            ≈ 2000 tokens → $0.0012
总计 ≈ $0.005 / 每 100 章全量校验
```

---

## 11. 部署方案

### 11.1 开发环境

```yaml
# docker-compose.dev.yml

version: '3.8'

services:
  weaviate:
    image: semitechnologies/weaviate:1.24.0
    ports:
      - "8080:8080"
    environment:
      QUERY_DEFAULTS_LIMIT: 20
      AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED: 'true'
      PERSISTENCE_DATA_PATH: '/var/lib/weaviate'
      DEFAULT_VECTORIZER_MODULE: 'none'
    volumes:
      - weaviate_data:/var/lib/weaviate

  postgres:
    image: pgvector/pgvector:pg16
    ports:
      - "5432:5432"
    environment:
      POSTGRES_USER: novel
      POSTGRES_PASSWORD: novel_dev
      POSTGRES_DB: novel_ai
    volumes:
      - pg_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

volumes:
  weaviate_data:
  pg_data:
  redis_data:
```

### 11.2 初始化流程

```
项目创建 → M01-M07 跑完
                ↓
     IndexManager.index_settings()
     → 设定入库 Weaviate (NovelSetting)
                ↓
     M08-M12 跑完（规划层）
                ↓
     伏笔计划入库 PostgreSQL (foreshadowing)
     角色初始状态入库 PostgreSQL (character_state)
                ↓
     开始逐章生成
                ↓
     每章完成后：
     ├── SummaryService.generate_chapter_summary()  → Redis + Weaviate
     ├── IndexManager.index_chapter_facts()          → Weaviate (NovelFact)
     ├── IndexManager.index_chapter_content()        → Weaviate (ChapterSegment)
     ├── 更新 character_state (PostgreSQL)
     └── 更新 foreshadowing status (PostgreSQL)
                ↓
     每 100 章：
     ├── SummaryService.generate_milestone_summary()
     └── 全量一致性校验
```

---

## 附录 A — Chunk 数据结构

```python
from dataclasses import dataclass, field

@dataclass
class Chunk:
    """统一的 Chunk 数据结构"""
    id: str                                # 全局唯一 ID
    content: str                           # 文本内容
    metadata: dict = field(default_factory=dict)  # 元数据
    vector: list[float] | None = None      # 嵌入向量（可延迟填充）
```

## 附录 B — RetrievalConfig 默认值

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `settings_top_k` | 10 | 设定检索返回条数 |
| `settings_min_score` | 0.5 | 设定检索最低相似度 |
| `facts_top_k` | 15 | 事实检索返回条数 |
| `facts_min_score` | 0.4 | 事实检索最低相似度 |
| `summary_count` | 5 | 注入前文摘要数量 |
| `enable_style_reference` | true | 是否启用风格参考 |
| `hybrid_alpha` | 0.7 | 混合检索向量权重 |

## 附录 C — 监控指标

| 指标 | 采集方式 | 报警阈值 |
|------|---------|---------|
| 检索延迟 P95 | 日志 | > 200ms |
| 检索召回为空比例 | 日志 | > 10% |
| Embedding 服务延迟 | 日志 | > 500ms |
| Weaviate 磁盘使用 | 监控 | > 80% |
| 事实库增长速率 | 日志 | > 50条/章 |
| 摘要 Redis 命中率 | 日志 | < 90% |
