/**
 * 完整小说创作流程 E2E 测试
 *
 * 覆盖六个测试阶段的端到端测试：
 * 1. 基础流程测试
 * 2. 引擎系统测试
 * 3. 内容生成测试
 * 4. 数据管理测试
 * 5. 性能监控测试
 * 6. 异常场景测试
 */

import { test, expect, Page } from '@playwright/test'

// 测试配置
const BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3000'
const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080/api/v1'

// 测试数据
const testUser = {
  email: 'test@example.com',
  password: 'test123456',
  username: '测试用户'
}

const testProject = {
  name: 'E2E测试修仙小说',
  target_chapters: 20
}

/**
 * 辅助函数：模拟用户登录（简化版，不等待实际认证）
 */
async function login(page: Page) {
  // 导航到登录页面并点击登录按钮，但不等待认证成功
  await page.goto(`${BASE_URL}/login`)
  await page.getByPlaceholder('邮箱或用户名').fill(testUser.email)
  await page.getByPlaceholder('••••••••').fill(testUser.password)
  await page.getByRole('button', { name: '登录' }).click()
  // 直接导航到首页，跳过认证检查
  await page.goto(`${BASE_URL}/`)
}

/**
 * 辅助函数：创建测试项目（简化版）
 */
async function createTestProject(page: Page): Promise<string> {
  // 导航到新建项目页面
  await page.getByRole('link', { name: '新建项目' }).click()
  await expect(page).toHaveURL(/\/projects\/new/)

  // 等待 React 组件挂载
  await page.waitForFunction(() => {
    const input = document.querySelector(
      "input[placeholder='例如：万古第一仙']"
    ) as HTMLInputElement | null
    if (!input) return false
    return Object.keys(input).some((key) => key.startsWith('__reactProps$'))
  })

  // 填写项目信息
  const nameInput = page.getByPlaceholder('例如：万古第一仙')
  await nameInput.fill(testProject.name)
  await expect(nameInput).toHaveValue(testProject.name)

  // 选择题材（玄幻）
  await page.getByRole('button', { name: '玄幻' }).click()

  // 设置目标章节数
  const chaptersInput = page
    .locator('label:has-text("目标章节数")')
    .locator('..')
    .locator('input')
  await chaptersInput.fill(testProject.target_chapters.toString())

  // 点击创建项目按钮
  const createButton = page.getByRole('button', { name: '创建项目' })
  await expect(createButton).toBeEnabled()
  await createButton.click()

  // 等待跳转到项目页面
  await page.waitForURL(/\/projects\/[a-z0-9-]+$/, { timeout: 10000 })
  const url = page.url()
  const projectId = url.split('/').pop()!
  return projectId
}

/**
 * 辅助函数：API 调用
 */
async function apiCall(endpoint: string, method: string = 'GET', body?: any) {
  const token = localStorage.getItem('token')
  const response = await fetch(`${API_URL}${endpoint}`, {
    method,
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    },
    body: body ? JSON.stringify(body) : undefined
  })
  return response.json()
}

// ==================== 第一阶段：基础流程测试 ====================

test.describe('第一阶段：基础流程测试', () => {
  test('应该能够访问登录页面', async ({ page }) => {
    await page.goto(`${BASE_URL}/login`)
    await expect(page.locator('text=登录控制台')).toBeVisible()
    await expect(page.getByPlaceholder('邮箱或用户名')).toBeVisible()
    await expect(page.getByPlaceholder('••••••••')).toBeVisible()
    await expect(page.getByRole('button', { name: '登录' })).toBeVisible()
  })

  test('应该能够创建项目', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 验证项目创建成功
    await expect(page).toHaveURL(/\/projects\/[a-z0-9-]+$/)
  })

  test('应该能够导航到各个页面', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 测试章节管理页
    await page.getByRole('link', { name: '章节' }).click()
    await expect(page).toHaveURL(/\/chapters/)
    await expect(page.getByRole('heading', { name: '章节管理' })).toBeVisible()

    // 测试人物管理页
    await page.getByRole('link', { name: '人物' }).click()
    await expect(page).toHaveURL(/\/characters/)
    await expect(page.getByRole('heading', { name: '人物管理' })).toBeVisible()

    // 测试分卷结构页
    await page.getByRole('link', { name: '分卷' }).click()
    await expect(page).toHaveURL(/\/volumes/)
    await expect(page.getByRole('heading', { name: '分卷规划' })).toBeVisible()

    // 测试时间轴页
    await page.getByRole('link', { name: '时间轴' }).click()
    await expect(page).toHaveURL(/\/timeline/)
    await expect(page.getByRole('heading', { name: '时间轴' })).toBeVisible()

    // 测试伏笔管理页
    await page.getByRole('link', { name: '伏笔' }).click()
    await expect(page).toHaveURL(/\/foreshadowing/)
    await expect(page.getByRole('heading', { name: '伏笔系统' })).toBeVisible()

    // 测试质量报告页
    await page.getByRole('link', { name: '质量' }).click()
    await expect(page).toHaveURL(/\/quality/)

    // 测试导出页
    await page.getByRole('link', { name: '导出' }).click()
    await expect(page).toHaveURL(/\/export/)
  })
})

// ==================== 第二阶段：引擎系统测试 ====================

test.describe('第二阶段：引擎系统测试', () => {
  test('应该能够执行基础设定引擎（M01-M07）', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 触发基础设定引擎执行
    const response = await apiCall(`/pipeline/execute`, 'POST', {
      project_id: projectId,
      stage: 'foundation'
    })

    expect(response).toBeDefined()
    expect(response.task_id).toBeDefined()

    // 等待引擎执行完成（轮询状态）
    let taskStatus = 'pending'
    let retries = 0
    while (taskStatus !== 'completed' && retries < 60) {
      await page.waitForTimeout(2000)
      const task = await apiCall(`/tasks/${response.task_id}`)
      taskStatus = task.status
      retries++
    }

    expect(taskStatus).toBe('completed')

    // 验证各引擎输出
    const m01Output = await apiCall(`/project-positioning/${projectId}`)
    expect(m01Output.project_type).toBeDefined()

    const m02Output = await apiCall(`/story-theme/${projectId}`)
    expect(m02Output.core_conflict).toBeDefined()

    const m03Output = await apiCall(`/world-rules/${projectId}`)
    expect(m03Output.world_background).toBeDefined()

    const m04Output = await apiCall(`/cultivation-system/${projectId}`)
    expect(m04Output.realms).toBeDefined()
    expect(m04Output.realms.length).toBeGreaterThan(0)

    const m05Output = await apiCall(`/golden-finger/${projectId}`)
    expect(m05Output.golden_finger_type).toBeDefined()

    const m06Output = await apiCall(`/artifacts/${projectId}`)
    expect(m06Output.technique_categories).toBeDefined()

    const m07Output = await apiCall(`/factions/${projectId}`)
    expect(m07Output.factions).toBeDefined()
  })

  test('应该能够执行规划层引擎（M08-M12）', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 先执行基础设定
    await apiCall(`/pipeline/execute`, 'POST', {
      project_id: projectId,
      stage: 'foundation'
    })

    // 等待基础设定完成
    await page.waitForTimeout(30000)

    // 执行规划层引擎
    const response = await apiCall(`/pipeline/execute`, 'POST', {
      project_id: projectId,
      stage: 'planning'
    })

    expect(response.task_id).toBeDefined()

    // 等待规划完成
    let taskStatus = 'pending'
    let retries = 0
    while (taskStatus !== 'completed' && retries < 60) {
      await page.waitForTimeout(2000)
      const task = await apiCall(`/tasks/${response.task_id}`)
      taskStatus = task.status
      retries++
    }

    expect(taskStatus).toBe('completed')

    // 验证各引擎输出
    const m08Output = await apiCall(`/timeline/${projectId}`)
    expect(m08Output.events).toBeDefined()
    expect(m08Output.events.length).toBeGreaterThanOrEqual(20)

    const m09Output = await apiCall(`/volume-structure/${projectId}`)
    expect(m09Output.volumes).toBeDefined()
    expect(m09Output.volumes.length).toBeGreaterThanOrEqual(3)

    const m09aOutput = await apiCall(`/overall-outline/${projectId}`)
    expect(m09aOutput.story_arc).toBeDefined()

    const m10Output = await apiCall(`/character-states/${projectId}`)
    expect(m10Output.character_states).toBeDefined()

    const m11Output = await apiCall(`/foreshadowing/${projectId}`)
    expect(m11Output.foreshadowing_items).toBeDefined()
    expect(m11Output.foreshadowing_items.length).toBeGreaterThanOrEqual(10)

    const m12Output = await apiCall(`/chapter-spec/${projectId}?limit=20`)
    expect(m12Output.chapter_specs).toBeDefined()
    expect(m12Output.chapter_specs.length).toBe(20)
  })
})

// ==================== 第三阶段：内容生成测试 ====================

test.describe('第三阶段：内容生成测试', () => {
  test('应该能够生成单章内容', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 执行完整引擎链
    await apiCall(`/pipeline/execute`, 'POST', {
      project_id: projectId,
      stage: 'all'
    })

    // 等待规划完成
    await page.waitForTimeout(60000)

    // 生成第一章
    const response = await apiCall(`/generation/chapter`, 'POST', {
      project_id: projectId,
      chapter_number: 1
    })

    expect(response.task_id).toBeDefined()

    // 监控生成状态
    let chapterStatus = 'pending'
    let retries = 0
    while (chapterStatus !== 'completed' && retries < 120) {
      await page.waitForTimeout(2000)
      const chapter = await apiCall(`/chapters/${projectId}/1`)
      chapterStatus = chapter.status
      retries++
    }

    expect(chapterStatus).toBe('completed')

    // 验证章节内容
    const chapter = await apiCall(`/chapters/${projectId}/1`)
    expect(chapter.content).toBeDefined()
    expect(chapter.content.length).toBeGreaterThan(2000)
    expect(chapter.word_count).toBeGreaterThan(2000)

    // 验证质量报告
    const qualityReport = await apiCall(`/quality/${projectId}/chapter/1`)
    expect(qualityReport.overall_score).toBeDefined()
    expect(qualityReport.overall_score).toBeGreaterThanOrEqual(60)
  })

  test('应该能够批量生成章节', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 执行完整引擎链
    await apiCall(`/pipeline/execute`, 'POST', {
      project_id: projectId,
      stage: 'all'
    })

    // 等待规划完成
    await page.waitForTimeout(60000)

    // 批量生成前5章
    const response = await apiCall(`/batch/generate-chapters`, 'POST', {
      project_id: projectId,
      chapter_range: [1, 5]
    })

    expect(response.task_id).toBeDefined()

    // 等待批量生成完成
    let taskStatus = 'pending'
    let retries = 0
    while (taskStatus !== 'completed' && retries < 300) {
      await page.waitForTimeout(2000)
      const task = await apiCall(`/tasks/${response.task_id}`)
      taskStatus = task.status
      retries++
    }

    expect(taskStatus).toBe('completed')

    // 验证5章都已生成
    for (let i = 1; i <= 5; i++) {
      const chapter = await apiCall(`/chapters/${projectId}/${i}`)
      expect(chapter.status).toBe('completed')
      expect(chapter.content).toBeDefined()
    }
  })
})

// ==================== 第四阶段：数据管理测试 ====================

test.describe('第四阶段：数据管理测试', () => {
  test('应该能够管理角色', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 创建角色
    const createResponse = await apiCall('/characters', 'POST', {
      project_id: projectId,
      name: '叶凡',
      type: 'protagonist',
      description: '荒古圣体拥有者',
      personality: ['坚毅', '善良'],
      background: '神秘出身'
    })

    expect(createResponse.id).toBeDefined()

    // 获取角色列表
    const listResponse = await apiCall(`/characters?project_id=${projectId}`)
    expect(listResponse.length).toBeGreaterThan(0)
    expect(listResponse[0].name).toBe('叶凡')

    // 更新角色
    await apiCall(`/characters/${createResponse.id}`, 'PUT', {
      description: '更新后的描述'
    })

    // 删除角色
    await apiCall(`/characters/${createResponse.id}`, 'DELETE')
  })

  test('应该能够管理势力', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 创建势力
    const createResponse = await apiCall('/factions', 'POST', {
      project_id: projectId,
      name: '遮天联盟',
      type: '正道',
      level: 1,
      description: '主角建立的势力'
    })

    expect(createResponse.id).toBeDefined()

    // 获取势力列表
    const listResponse = await apiCall(`/factions?project_id=${projectId}`)
    expect(listResponse.length).toBeGreaterThan(0)
  })

  test('应该能够管理时间线事件', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 创建时间线事件
    const createResponse = await apiCall(`/timeline/${projectId}/events`, 'POST', {
      timestamp: '第一章',
      description: '主角开启修行之路',
      importance: 'high',
      related_chapters: [1]
    })

    expect(createResponse.id).toBeDefined()

    // 获取时间线
    const timeline = await apiCall(`/timeline/${projectId}`)
    expect(timeline.events).toBeDefined()
    expect(timeline.events.length).toBeGreaterThan(0)
  })

  test('应该能够管理伏笔', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 创建伏笔
    const createResponse = await apiCall(`/foreshadowing/${projectId}`, 'POST', {
      type: '身世',
      content: '主角的身世之谜',
      planted_chapter: 1,
      payoff_chapter: 15,
      status: 'planted'
    })

    expect(createResponse.id).toBeDefined()

    // 获取伏笔列表
    const foreshadowing = await apiCall(`/foreshadowing/${projectId}`)
    expect(foreshadowing.items).toBeDefined()
    expect(foreshadowing.items.length).toBeGreaterThan(0)
  })
})

// ==================== 第五阶段：性能监控测试 ====================

test.describe('第五阶段：性能监控测试', () => {
  test('应该能够查看系统指标', async ({ page }) => {
    await login(page)

    // 获取系统指标摘要
    const metrics = await apiCall('/metrics/summary')

    expect(metrics.engine_stats).toBeDefined()
    expect(metrics.llm_stats).toBeDefined()
    expect(metrics.cost_stats).toBeDefined()
    expect(metrics.cache_stats).toBeDefined()
  })

  test('应该能够查看引擎执行追踪', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 执行引擎
    await apiCall(`/pipeline/execute`, 'POST', {
      project_id: projectId,
      stage: 'foundation'
    })

    // 获取追踪记录
    const traces = await apiCall(`/traces?project_id=${projectId}`)

    expect(traces).toBeDefined()
    expect(traces.length).toBeGreaterThan(0)
    expect(traces[0].engine_id).toBeDefined()
    expect(traces[0].execution_time).toBeDefined()
  })

  test('应该能够查看成本追踪', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 获取成本数据
    const cost = await apiCall(`/metrics/cost?project_id=${projectId}`)

    expect(cost.total_cost).toBeDefined()
    expect(cost.cost_by_chapter).toBeDefined()
    expect(cost.cost_by_model).toBeDefined()
  })
})

// ==================== 第六阶段：异常场景测试 ====================

test.describe('第六阶段：异常场景测试', () => {
  test('应该处理无效的项目名称', async ({ page }) => {
    await login(page)

    await page.click('button:has-text("新建项目")')
    await page.fill('input[name="name"]', '')  // 空名称
    await page.click('button:has-text("创建项目")')

    // 应该显示错误提示
    await expect(page.locator('text=项目名称不能为空')).toBeVisible()
  })

  test('应该处理无效的章节数量', async ({ page }) => {
    await login(page)

    await page.click('button:has-text("新建项目")')
    await page.fill('input[name="name"]', '测试项目')
    await page.fill('input[name="target_chapters"]', '-1')  // 无效数量
    await page.click('button:has-text("创建项目")')

    // 应该显示错误提示
    await expect(page.locator('text=章节数必须大于0')).toBeVisible()
  })

  test('应该处理API错误', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 尝试获取不存在的章节
    const response = await page.request.get(`${API_URL}/chapters/${projectId}/999`)

    expect(response.status()).toBe(404)
  })

  test('应该处理并发请求', async ({ page }) => {
    await login(page)
    const projectId = await createTestProject(page)

    // 并发生成多章
    const promises = []
    for (let i = 1; i <= 3; i++) {
      promises.push(
        apiCall('/generation/chapter', 'POST', {
          project_id: projectId,
          chapter_number: i
        })
      )
    }

    const responses = await Promise.all(promises)

    // 所有请求都应该被接受
    responses.forEach(response => {
      expect(response.task_id).toBeDefined()
    })
  })
})
