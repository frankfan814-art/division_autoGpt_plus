# 06 质量审核与一致性控制

> 质量审核是“长篇稳定性”的核心保障，采用**规则引擎 + LLM 审核**双轨机制。

---

## 1. 双轨校验机制

- **HardValidator（规则引擎）**：确定性冲突、零幻觉
- **ConsistencyChecker（LLM 软校验）**：语义冲突、合理性判断

合并后生成 `ConsistencyCheckResult`，作为是否重写的依据。

详见 [docs/modules/M14-quality-review/implementation.md](docs/modules/M14-quality-review/implementation.md)。

---

## 2. 规则引擎覆盖范围（摘要）

| 规则 ID | 检查项 | 严重级别 |
|---|---|---|
| CR-001 | 境界倒退 | critical |
| CR-002 | 死亡角色复活 | critical |
| CR-003 | 位置不合理 | major |
| CR-004 | 功法未习得 | major |
| CR-006 | 物品已消耗仍使用 | minor |

---

## 3. 质量评分维度

- plot（剧情推进）
- character（角色塑造）
- writing（文笔质量）
- foreshadowing（伏笔执行）
- pacing（节奏控制）

质量阈值由 `QualityConfig` 决定，见 M14 实现文档。

---

## 4. 重写决策

```
if 质量通过 && 冲突率 < 阈值 && 无 critical → approve
elif 重写次数 >= 3 → manual_review
else → rewrite
```

---

## 5. 审核输出

- `QualityReport`
- `ConsistencyCheckResult`
- `rewrite_feedback`

---

## 6. 与流水线的关系

质量审核是 M13→M10 的“闸门”，未通过不得回写状态。流程见
[docs/technical/04-Pipeline.md](docs/technical/04-Pipeline.md)。
