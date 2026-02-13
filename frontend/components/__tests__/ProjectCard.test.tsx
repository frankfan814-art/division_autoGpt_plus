/**
 * ProjectCard 组件单元测试
 *
 * 测试项目卡片组件的核心功能：
 * - 渲染项目信息
 * - 显示项目状态
 * - 处理点击事件
 * - 显示项目统计
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { ProjectCard } from '../project/ProjectCard'

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn()
  })
}))

describe('ProjectCard', () => {
  const mockProject = {
    id: '1',
    name: '测试修仙小说',
    target_chapters: 20,
    status: 'created',
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z'
  }

  const mockStats = {
    total_chapters: 20,
    completed_chapters: 5,
    in_progress_chapters: 2,
    pending_chapters: 13
  }

  it('should render project name', () => {
    render(<ProjectCard project={mockProject} stats={mockStats} />)
    expect(screen.getByText('测试修仙小说')).toBeTruthy()
  })

  it('should render target chapters', () => {
    render(<ProjectCard project={mockProject} stats={mockStats} />)
    expect(screen.getByText(/20/)).toBeTruthy()
  })

  it('should render project status', () => {
    render(<ProjectCard project={mockProject} stats={mockStats} />)
    expect(screen.getByText('已创建')).toBeTruthy()
  })

  it('should render completed chapters count', () => {
    render(<ProjectCard project={mockProject} stats={mockStats} />)
    expect(screen.getByText('5 / 20')).toBeTruthy()
  })

  it('should render progress bar', () => {
    render(<ProjectCard project={mockProject} stats={mockStats} />)
    const progressBar = screen.getByRole('progressbar')
    expect(progressBar).toBeTruthy()
    // 进度应该是 25% (5/20)
    expect(progressBar).toHaveStyle({ width: '25%' })
  })

  it('should handle click event', () => {
    const onClick = vi.fn()
    render(
      <ProjectCard
        project={mockProject}
        stats={mockStats}
        onClick={onClick}
      />
    )

    const card = screen.getByText('测试修仙小说').closest('div')
    fireEvent.click(card!)

    expect(onClick).toHaveBeenCalledWith('1')
  })

  it('should show different status colors', () => {
    const { rerender } = render(
      <ProjectCard project={mockProject} stats={mockStats} />
    )
    expect(screen.getByText('已创建')).toHaveClass('text-gray-600')

    rerender(
      <ProjectCard
        project={{ ...mockProject, status: 'in_progress' }}
        stats={mockStats}
      />
    )
    expect(screen.getByText('进行中')).toHaveClass('text-blue-600')
  })

  it('should render creation date', () => {
    render(<ProjectCard project={mockProject} stats={mockStats} />)
    expect(screen.getByText(/2024/)).toBeTruthy()
  })
})
