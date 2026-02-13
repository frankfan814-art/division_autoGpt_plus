# M01 数据模型

## 1.1 核心数据结构

### ProjectConfig

项目配置，包含所有基础设定信息。

```typescript
interface ProjectConfig {
  // 基本信息
  id: string;                  // 配置唯一标识
  name: string;                // 项目名称
  created_at: Date;            // 创建时间
  updated_at: Date;            // 更新时间

  // 题材设定
  genre: Genre;                // 题材类型

  // 受众设定
  target_audience: AudienceProfile;

  // 篇幅设定
  scale: ScaleConfig;

  // 约束设定
  restrictions: RestrictionConfig;

  // 风格设定
  style: StyleConfig;
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| id | string | 是 | - | 格式: `cfg_<uuid>` |
| name | string | 是 | - | 项目名称 |
| genre | Genre | 是 | - | 题材类型 |
| target_audience | AudienceProfile | 是 | - | 目标受众画像 |
| scale | ScaleConfig | 是 | - | 篇幅配置 |
| restrictions | RestrictionConfig | 是 | - | 约束配置 |
| style | StyleConfig | 是 | - | 风格配置 |
| created_at | Date | 是 | now | 创建时间 |
| updated_at | Date | 是 | now | 更新时间 |

---

### Genre

题材类型枚举。

```typescript
enum Genre {
  FANTASY = '玄幻',      // 东方玄幻
  XIANXIA = '仙侠',      // 仙侠修真
  CULTIVATION = '修真',  // 纯修真
  ISEKAI = '异世界'      // 异世界穿越
}
```

---

### AudienceProfile

目标受众画像。

```typescript
interface AudienceProfile {
  age_range: AgeRange;
  gender: Gender;
  reading_habits: string[];
  interests: string[];
  content_preferences: ContentPreferences;
}

enum AgeRange {
  TEEN = '13-18',
  YOUNG_ADULT = '18-35',
  ADULT = '35+'
}

enum Gender {
  MALE = 'male',
  FEMALE = 'female',
  ALL = 'all'
}

interface ContentPreferences {
  pace: 'fast' | 'medium' | 'slow';
  tone: 'serious' | 'humorous' | 'dark';
  complexity: 'simple' | 'medium' | 'complex';
}
```

---

### ScaleConfig

篇幅配置。

```typescript
interface ScaleConfig {
  total_chapters: number;
  words_per_chapter: number;
  total_words: number;
  update_schedule: UpdateSchedule;
}

interface UpdateSchedule {
  chapters_per_day: number;
  chapters_per_week: number;
  expected_duration_days: number;
}
```

**计算规则**：
```typescript
total_words = total_chapters * words_per_chapter
expected_duration_days = total_chapters / chapters_per_day
```

---

### RestrictionConfig

约束配置。

```typescript
interface RestrictionConfig {
  political: boolean;        // 禁止政治敏感
  religious: boolean;        // 禁止宗教争议
  violent: boolean;          // 禁止过度暴力
  sexual: boolean;           // 禁止色情内容
  custom_restrictions: string[]; // 自定义约束
}
```

**违规级别**：

```typescript
enum ViolationLevel {
  CRITICAL = 'critical',  // 严重：直接拒绝
  HIGH = 'high',         // 高：强烈警告
  MEDIUM = 'medium',     // 中：提示修改
  LOW = 'low'           // 低：建议调整
}

interface Violation {
  type: string;
  level: ViolationLevel;
  position: number;      // 在文本中的位置
  length: number;        // 违规内容长度
  description: string;
  suggestion?: string;
}
```

---

### StyleConfig

风格配置。

```typescript
interface StyleConfig {
  // 基调
  tone: string;           // 如：爽文、虐文、幽默

  // 黑暗程度
  darkness: 'light' | 'medium' | 'dark';

  // 节奏
  pace: 'fast' | 'medium' | 'slow';

  // 描写风格
  description_style: {
    detail_level: 'minimal' | 'balanced' | 'detailed';
    dialogue_ratio: number;  // 对话占比 0-1
    internal_monologue: boolean;
  };

  // 战斗风格
  combat_style: {
    frequency: 'rare' | 'occasional' | 'frequent';
    detail_level: 'simple' | 'strategic' | 'graphic';
  };
}
```

---

## 1.2 辅助数据结构

### UserPreferences

用户输入偏好。

```typescript
interface UserPreferences {
  genre?: Genre;
  targetAudience?: Partial<AudienceProfile>;
  scale?: Partial<ScaleConfig>;
  restrictions?: Partial<RestrictionConfig>;
  style?: Partial<StyleConfig>;
}
```

---

### ConfigUpdate

配置更新请求。

```typescript
interface ConfigUpdate {
  configId: string;
  changes: Partial<ProjectConfig>;
  reason?: string;
}
```

---

## 1.3 数据关系

```mermaid
erDiagram
    ProjectConfig ||--o| Genre : "使用"
    ProjectConfig ||--o| AudienceProfile : "定义"
    ProjectConfig ||--o| ScaleConfig : "设定"
    ProjectConfig ||--o| RestrictionConfig : "约束"
    ProjectConfig ||--o| StyleConfig : "风格"
    Genre ||--o| AudienceProfile : "影响"
    Genre ||--o| StyleConfig : "影响"
    ScaleConfig ||--o| UpdateSchedule : "包含"
```

---

## 1.4 数据验证

```python
from pydantic import BaseModel, Field, validator

class ProjectConfigModel(BaseModel):
    """项目配置数据模型"""
    id: str = Field(..., pattern=r'^cfg_[a-z0-9]+$')
    name: str = Field(..., min_length=1, max_length=100)
    genre: Genre
    target_audience: AudienceProfile
    scale: ScaleConfig
    restrictions: RestrictionConfig
    style: StyleConfig

    @validator('scale')
    def validate_scale(cls, v):
        """验证篇幅配置"""
        if v.total_chapters < 100 or v.total_chapters > 10000:
            raise ValueError('章节数必须在100-10000之间')
        if v.words_per_chapter < 1000 or v.words_per_chapter > 10000:
            raise ValueError('每章字数必须在1000-10000之间')
        return v

    class Config:
        json_schema_extra = {
            'example': {
                'id': 'cfg_123',
                'name': '示例项目',
                'genre': '玄幻',
                # ...
            }
        }
```

---

## 1.5 数据持久化

### 存储方式

| 数据类型 | 存储位置 | 格式 | 保留时间 |
|----------|----------|------|----------|
| 项目配置 | PostgreSQL | JSON | 永久 |
| 配置历史 | PostgreSQL | JSON | 180天 |
| 违规记录 | PostgreSQL | JSON | 90天 |
| 审计日志 | Elasticsearch | JSON | 365天 |

### 数据迁移

```python
async def migrate_config_v1_to_v2(old_config: dict) -> ProjectConfig:
    """配置数据迁移"""
    # 添加新字段的默认值
    if 'style' not in old_config:
        old_config['style'] = get_default_style(old_config['genre'])
    return ProjectConfig(**old_config)
```
