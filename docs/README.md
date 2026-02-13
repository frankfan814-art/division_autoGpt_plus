# AI 长篇玄幻小说创作系统 - 文档中心

> **项目目标**：大模型创作长篇网络玄幻小说，约 2000 章 × 3000 字 ≈ 600 万字

---

## 📁 文档结构

```
docs/
├── README.md                          # 📚 本文件
├── PRD.md                             # 📋 项目需求文档
├── technical/                         # 🧭 工程技术文档（落地规范）
│   ├── README.md                      # 技术文档总览
│   ├── 01-Architecture.md             # 架构与模块地图
│   ├── 02-Data-Model.md               # 数据模型
│   ├── 03-API.md                      # API 约定
│   ├── 04-Pipeline.md                 # 章节生成流水线
│   ├── 05-RAG-Memory.md               # RAG 与记忆架构
│   ├── 06-Quality-Review.md           # 质量审核与一致性控制
│   ├── 07-Operations.md               # 运行部署与可观测性
│   ├── 08-Testing.md                  # 测试与验收
│   └── 09-Frontend-UX.md              # 前端交互与页面规范
├── architecture/                       # 🏗️ 架构设计
│   ├── Multi-Agent-Architecture.md    # Multi-Agent 引擎架构
│   ├── Prompt-Engineering-Guide.md    # Prompt 工程指南
│   └── RAG-Technical-Design.md        # RAG 技术方案
└── modules/                           # 📦 16个模块（含M09a整体大纲与M15 CLI）
    ├── .template-overview.md          # 概览模板
    ├── .template-api.md               # API模板
    ├── .template-data-model.md        # 数据模型模板
    ├── .template-implementation.md    # 实现指南模板
    ├── .template-tests.md             # 测试计划模板
    │
    ├── M01-project-positioning/       # 模块1：项目定位
    │   ├── README.md                  # 模块概览
    │   ├── overview.md                # 功能详解
    │   ├── api.md                     # API设计
    │   ├── data-model.md              # 数据模型
    │   ├── implementation.md          # 实现指南
    │   └── tests.md                   # 测试计划
    │
    ├── M02-story-theme/               # 模块2：故事母题
    ├── M03-world-rules/               # 模块3：世界规则
    ├── M04-cultivation-system/        # 模块4：修炼体系
    ├── M05-golden-finger/             # 模块5：金手指
    ├── M06-artifacts/                 # 模块6：功法法宝
    ├── M07-faction/                   # 模块7：势力架构
    ├── M08-timeline/                  # 模块8：时间轴
    ├── M09-volume-structure/          # 模块9：分卷结构
    ├── M09a-overall-outline/          # 模块9a：整体大纲
    ├── M10-character-state/           # 模块10：人物状态
    ├── M11-foreshadowing/             # 模块11：伏笔系统
    ├── M12-chapter-spec/              # 模块12：章节规格
    ├── M13-chapter-generation/        # 模块13：章节生成
    ├── M14-quality-review/            # 模块14：质量审核
    └── M15-cli-tool/                  # 模块15：CLI工具
```

---

## 📚 文档导航

### 核心文档

| 文档 | 描述 |
|------|------|
| **[PRD](./PRD.md)** | 项目需求文档 - 项目概述、业务需求、功能需求、技术栈 |
| **[Multi-Agent 架构](./architecture/Multi-Agent-Architecture.md)** | 系统架构设计 - 引擎接口、编排引擎、通信层 |
| **[Prompt 工程指南](./architecture/Prompt-Engineering-Guide.md)** | Prompt 设计规范 - 模板体系、模型选型、Token 预算、Few-Shot 库 |
| **[RAG 技术方案](./architecture/RAG-Technical-Design.md)** | RAG 检索增强 - Embedding、向量库 Schema、检索 Pipeline、滚动摘要、事实库 |
| **[测评定义](./SRS/07-Evaluation-Definition.md)** | 质量/一致性/成本/性能的测评方法与计算规则 |

### 工程技术文档（落地规范）

| 文档 | 描述 |
|------|------|
| **[技术文档总览](./technical/README.md)** | 阅读顺序与交叉引用 |
| **[架构与模块地图](./technical/01-Architecture.md)** | 引擎责任与拓扑 |
| **[数据模型](./technical/02-Data-Model.md)** | 事实库、角色状态、章节实体 |
| **[API 约定](./technical/03-API.md)** | 引擎接口与错误码规范 |
| **[章节流水线](./technical/04-Pipeline.md)** | 章节生成与并行化流程 |
| **[RAG 与记忆](./technical/05-RAG-Memory.md)** | 三级记忆架构 |
| **[质量审核](./technical/06-Quality-Review.md)** | 双轨校验与重写决策 |
| **[运行部署](./technical/07-Operations.md)** | 环境、监控与故障处理 |
| **[测试与验收](./technical/08-Testing.md)** | 测试分层与验收指标 |
| **[前端交互与页面](./technical/09-Frontend-UX.md)** | 信息架构、页面清单与交互规范 |

### 模块文档

每个模块包含5个详细子文档：

| 子文档 | 描述 |
|--------|------|
| **README.md** | 模块概览和快速开始 |
| **overview.md** | 功能详解、约束条件、边界情况 |
| **api.md** | API接口设计、事件定义、调用示例 |
| **data-model.md** | 数据结构定义、数据关系、验证规则 |
| **implementation.md** | 代码实现指南、关键算法、配置说明 |
| **tests.md** | 测试计划、测试用例、性能指标 |

---

## 🚀 快速开始

### 1. 阅读项目需求

首先阅读 [PRD 文档](./PRD.md) 了解项目整体需求。

### 2. 理解系统架构

然后阅读 [Multi-Agent 架构文档](./architecture/Multi-Agent-Architecture.md) 理解：
- Multi-Agent 设计理念
- 14个核心引擎的接口规范
- 编排引擎的工作机制
- 引擎间的通信协议

### 3. 深入具体模块

最后根据需要查看具体模块的详细设计文档：

#### 基础设定层 (M01-M07)

| 模块 | 文档链接 |
|------|----------|
| **M01: 项目定位** | [README](./modules/M01-project-positioning/README.md) |
| **M02: 故事母题** | [README](./modules/M02-story-theme/README.md) |
| **M03: 世界规则** | [README](./modules/M03-world-rules/README.md) |
| **M04: 修炼体系** | [README](./modules/M04-cultivation-system/README.md) |
| **M05: 金手指** | [README](./modules/M05-golden-finger/README.md) |
| **M06: 功法法宝** | [README](./modules/M06-artifacts/README.md) |
| **M07: 势力架构** | [README](./modules/M07-faction/README.md) |

#### 规划层 (M08-M12，含M09a)

| 模块 | 文档链接 |
|------|----------|
| **M08: 时间轴** | [README](./modules/M08-timeline/README.md) |
| **M09: 分卷结构** | [README](./modules/M09-volume-structure/README.md) |
| **M09a: 整体大纲** | [README](./modules/M09a-overall-outline/README.md) |
| **M10: 人物状态** | [README](./modules/M10-character-state/README.md) |
| **M11: 伏笔系统** | [README](./modules/M11-foreshadowing/README.md) |
| **M12: 章节规格** | [README](./modules/M12-chapter-spec/README.md) |

#### 生成层 (M13-M14)

| 模块 | 文档链接 |
|------|----------|
| **M13: 章节生成** | [README](./modules/M13-chapter-generation/README.md) |
| **M14: 质量审核** | [README](./modules/M14-quality-review/README.md) |

#### 工具与运维 (M15)

| 模块 | 文档链接 |
|------|----------|
| **M15: CLI工具** | [README](./modules/M15-cli-tool/README.md) |

---

## 📋 14个核心引擎

> 注：M09a整体大纲作为规划层扩展模块，当前不单独列为引擎。

| 引擎ID | 模块名称 | 类别 | 依赖 |
|---------|----------|------|------|
| `engine.project-position` | 项目定位与约束定义 | FOUNDATION | - |
| `engine.story-theme` | 故事母题与冲突引擎 | FOUNDATION | engine.project-position |
| `engine.world-rules` | 世界观底层规则生成器 | FOUNDATION | engine.project-position, engine.story-theme |
| `engine.cultivation-system` | 修炼体系生成器 | FOUNDATION | engine.world-rules |
| `engine.golden-finger` | 金手指系统生成器 | FOUNDATION | engine.world-rules, engine.cultivation-system |
| `engine.artifacts` | 功法与法宝体系生成器 | FOUNDATION | engine.cultivation-system |
| `engine.faction` | 势力结构与社会架构生成器 | FOUNDATION | engine.cultivation-system |
| `engine.timeline` | 主线时间轴生成器 | PLANNING | engine.cultivation-system, engine.faction |
| `engine.volume-structure` | 分卷结构与模块划分生成器 | PLANNING | engine.cultivation-system, engine.timeline |
| `engine.character-state` | 人物状态机生成器 | PLANNING | engine.faction, engine.volume-structure |
| `engine.foreshadowing` | 伏笔埋设与回收系统 | PLANNING | engine.timeline, engine.volume-structure |
| `engine.chapter-spec` | 章节生成规格定义 | PLANNING | engine.volume-structure, engine.foreshadowing |
| `engine.chapter-generation` | 章节内容生成引擎 | GENERATION | engine.character-state, engine.foreshadowing, engine.chapter-spec |
| `engine.quality-review` | 质量审核与迭代修正系统 | GENERATION | engine.chapter-generation |

---

## 🔧 开发指南

### 开始开发新模块

1. 复制模板文件到模块文件夹
2. 根据模块功能填充模板内容
3. 更新本 README 中的模块状态

### 复制子文档模板

```bash
# 复制overview模板
cp modules/.template-overview.md modules/M02-story-theme/overview.md

# 复制api模板
cp modules/.template-api.md modules/M02-story-theme/api.md

# 复制其他模板...
```

---

## 📊 开发进度

| 模块 | 接口定义 | 核心逻辑 | 单元测试 | 文档完善 |
|------|----------|----------|----------|----------|
| M01 项目定位 | ✅ | ⏳ | ⏳ | ✅ |
| M02 故事母题 | ⏳ | ⏳ | ⏳ | ⏳ |
| M03 世界规则 | ⏳ | ⏳ | ⏳ | ⏳ |
| M04 修炼体系 | ⏳ | ⏳ | ⏳ | ⏳ |
| M05 金手指 | ⏳ | ⏳ | ⏳ | ⏳ |
| M06 功法法宝 | ⏳ | ⏳ | ⏳ | ⏳ |
| M07 势力架构 | ⏳ | ⏳ | ⏳ | ⏳ |
| M08 时间轴 | ⏳ | ⏳ | ⏳ | ⏳ |
| M09 分卷结构 | ⏳ | ⏳ | ⏳ | ⏳ |
| M09a 整体大纲 | ✅ | ⏳ | ⏳ | ✅ |
| M10 人物状态 | ⏳ | ⏳ | ⏳ | ⏳ |
| M11 伏笔系统 | ⏳ | ⏳ | ⏳ | ⏳ |
| M12 章节规格 | ⏳ | ⏳ | ⏳ | ⏳ |
| M13 章节生成 | ⏳ | ⏳ | ⏳ | ⏳ |
| M14 质量审核 | ⏳ | ⏳ | ⏳ | ⏳ |

**图例**：✅ 已完成 | ⏳ 待完成 | 🚧 进行中

---

## 📝 更新日志

| 日期 | 版本 | 更新内容 |
|------|------|----------|
| 2026-02-06 | 2.0.0 | 重构文档结构，每个模块独立文件夹，包含详细子文档 |
| 2026-02-06 | 1.0.0 | 初始版本，创建基础文档结构 |

---

## 📞 联系方式

如有问题或建议，请提交 Issue 或联系项目维护者。
