# 技术文档总览

本目录是**工程落地级技术文档**，从现有 PRD / SRS / 架构文档与模块设计中抽取内容，整理为开发团队可直接执行的技术规范。

> 说明：当前仓库为“纯文档工程”，暂无源码与可执行脚本；本文档以**设计规范 + 实施约束**为主，具体命令与脚本将在代码落地后补齐。

---

## 文档编号说明

| 编号 | 文档 | 状态 |
|------|------|------|
| 01 | Architecture | ✅ |
| 02 | Data-Model | ✅ |
| 03 | API | ✅ |
| 04 | Pipeline | ✅ |
| 05 | RAG-Memory | ✅ |
| 06 | Quality-Review | ✅ |
| 07 | Operations | ✅ |
| 08 | Testing | ✅ |
| 09 | Frontend-UX | ✅ |
| 10 | Database-Design | ✅ |
| 11 | Backend-Architecture | ✅ |
| 12–14 | *（预留编号，暂无对应文档）* | — |
| 15 | Infrastructure-Model | ✅ |

> 编号 12–14 为预留编号，供后续扩展使用（如安全规范、国际化方案、CI/CD 详细设计等），并非文档缺失。

---

## 阅读顺序（建议）

1. [01-Architecture.md](01-Architecture.md)
2. [04-Pipeline.md](04-Pipeline.md)
3. [05-RAG-Memory.md](05-RAG-Memory.md)
4. [06-Quality-Review.md](06-Quality-Review.md)
5. [02-Data-Model.md](02-Data-Model.md)
6. [03-API.md](03-API.md)
7. [07-Operations.md](07-Operations.md)
8. [08-Testing.md](08-Testing.md)
9. [09-Frontend-UX.md](09-Frontend-UX.md)
10. [10-Database-Design.md](10-Database-Design.md)
11. [11-Backend-Architecture.md](11-Backend-Architecture.md)
12. [15-Infrastructure-Model.md](15-Infrastructure-Model.md)

---

## 关联文档

- 需求与目标：[docs/PRD.md](docs/PRD.md)
- 架构与编排：[docs/architecture/Multi-Agent-Architecture.md](docs/architecture/Multi-Agent-Architecture.md)
- RAG 设计：[docs/architecture/RAG-Technical-Design.md](docs/architecture/RAG-Technical-Design.md)
- Prompt 规范：[docs/architecture/Prompt-Engineering-Guide.md](docs/architecture/Prompt-Engineering-Guide.md)
- 模块设计：docs/modules/*

---

## 本目录的交付物

- **架构与模块地图**：系统拓扑、引擎责任、依赖关系
- **核心流水线**：章节生成两阶段 pipeline + 并行化策略
- **一致性与质量**：双轨校验（规则引擎 + LLM）与重写机制
- **数据模型**：事实库、角色状态、伏笔、时间线、章节元信息
- **API 约定**：引擎接口、事件/任务对象、错误码与幂等策略
- **运行与部署规范**：环境变量、服务拆分、监控指标、告警与回滚
- **测试策略**：单测/集成/回归/验收映射
- **前端交互与页面**：信息架构、页面清单、交互规范
