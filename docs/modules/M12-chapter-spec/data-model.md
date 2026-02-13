# 数据模型

## ChapterSpec

```typescript
interface ChapterSpec {
  id: string;                      // 规格ID
  projectId: string;
  chapterNumber: number;
  title: string;
  titleSuggestion?: string;        // 标题建议
  
  // 剧情目标
  plotGoals: string[];              // 剧情目标列表
  mainConflict: string;             // 主要冲突
  expectedOutcome: string;          // 预期结果
  
  // 内容要求
  contentRequirements: {
    wordCount: {
      target: number;              // 目标字数
      min: number;                 // 最小字数
      max: number;                 // 最大字数
    };
    keyEvents: {
      order: number;               // 顺序
      event: string;               // 事件描述
      chapterPoint: number;        // 在章节中的位置(0-1)
    }[];
    sceneLocations: {
      location: string;           // 地点名称
      duration: number;            // 持续时长(章节数0-1)
    }[];
    involvedCharacters: {
      characterId: string;
      role: 'protagonist' | 'antagonist' | 'supporting';
      screenTime: number;          // 出场时长权重
    }[];
  };
  
  // 伏笔指令
  foreshadowingInstructions: {
    foreshadowingId: string;
    action: 'plant' | 'hint' | 'resolve';
    description: string;
    priority: 'high' | 'medium' | 'low';
    targetChapter?: string;        // 目标章节描述
  }[];
  
  // 创作约束
  constraints: {
    prohibitedItems: string[];     // 禁止事项
    prohibitedCharacters: string[]; // 禁止出场的角色
    styleReferenceChapter?: number; // 风格参考章节
    tone: string;                  // 文风基调
    pacing: 'slow' | 'normal' | 'fast';  // 节奏
  };
  
  // 元信息
  metadata: {
    volumeNumber: number;
    chapterInVolume: number;
    phase: string;                 // 所在阶段
    arcType?: string;              // 故事弧类型
    reviewGate?: {                 // 评审暂停点
      enabled: boolean;            // 是否启用
      gateType: 'milestone' | 'risk' | 'manual';
      reason?: string;
      requiredApprovers?: number;  // 需要的人工审批人数
    };
  };
  
  // 上一章摘要
  previousChapterSummary?: {
    chapterNumber: number;
    summary: string;
    keyEvents: string[];
    cliffhanger?: string;
  };
  
  version: number;
  status: 'draft' | 'approved' | 'used';
  createdAt: string;
  updatedAt: string;
}
```

## 字段说明

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| id | string | 是 | - | 规格唯一标识 |
| chapterNumber | number | 是 | - | 章节号 |
| title | string | 是 | - | 章节标题 |
| plotGoals | string[] | 是 | [] | 剧情目标 |
| mainConflict | string | 是 | - | 主要冲突 |
| contentRequirements.wordCount.target | number | 是 | 3000 | 目标字数 |
| foreshadowingInstructions | array | 是 | [] | 伏笔指令 |
| constraints.prohibitedItems | string[] | 是 | [] | 禁止事项 |

---

## 数据关系

```mermaid
erDiagram
    ChapterSpec ||--o| ForeshadowingInstruction : "contains"
    ChapterSpec }o--|| VolumePlan : "belongs_to"
    ChapterSpec }o--|| Chapter : "generates"
```
