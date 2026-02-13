/**
 * ChapterListTable 组件单元测试
 *
 * 测试章节列表表格组件的核心功能：
 * - 渲染章节列表
 * - 显示章节状态
 * - 处理章节选择
 * - 处理编辑操作
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { ChapterListTable } from '../chapter/ChapterListTable'

describe('ChapterListTable', () => {
  const mockChapters = [
    {
      id: '1',
      chapter_number: 1,
      title: '第一章：开端',
      status: 'completed',
      word_count: 3000,
      created_at: '2024-01-01T00:00:00Z'
    },
    {
      id: '2',
      chapter_number: 2,
      title: '第二章：修行',
      status: 'in_progress',
      word_count: 1500,
      created_at: '2024-01-02T00:00:00Z'
    },
    {
      id: '3',
      chapter_number: 3,
      title: '第三章：突破',
      status: 'pending',
      word_count: 0,
      created_at: '2024-01-03T00:00:00Z'
    }
  ]

  it('should render all chapters', () => {
    render(<ChapterListTable chapters={mockChapters} />)

    expect(screen.getByText('第一章：开端')).toBeTruthy()
    expect(screen.getByText('第二章：修行')).toBeTruthy()
    expect(screen.getByText('第三章：突破')).toBeTruthy()
  })

  it('should render chapter numbers', () => {
    render(<ChapterListTable chapters={mockChapters} />)

    expect(screen.getByText('1')).toBeTruthy()
    expect(screen.getByText('2')).toBeTruthy()
    expect(screen.getByText('3')).toBeTruthy()
  })

  it('should render chapter status badges', () => {
    render(<ChapterListTable chapters={mockChapters} />)

    expect(screen.getByText('已完成')).toBeTruthy()
    expect(screen.getByText('生成中')).toBeTruthy()
    expect(screen.getByText('待生成')).toBeTruthy()
  })

  it('should render word counts', () => {
    render(<ChapterListTable chapters={mockChapters} />)

    expect(screen.getByText('3000')).toBeTruthy()
    expect(screen.getByText('1500')).toBeTruthy()
    expect(screen.getByText('0')).toBeTruthy()
  })

  it('should handle row selection', () => {
    const onSelectionChange = vi.fn()
    render(
      <ChapterListTable
        chapters={mockChapters}
        onSelectionChange={onSelectionChange}
      />
    )

    const checkboxes = screen.getAllByRole('checkbox')
    fireEvent.click(checkboxes[1]) // 选择第一行（跳过表头的全选）

    expect(onSelectionChange).toHaveBeenCalledWith(['1'])
  })

  it('should handle edit button click', () => {
    const onEdit = vi.fn()
    render(
      <ChapterListTable
        chapters={mockChapters}
        onEdit={onEdit}
      />
    )

    const editButtons = screen.getAllByRole('button', { name: /编辑/ })
    fireEvent.click(editButtons[0])

    expect(onEdit).toHaveBeenCalledWith('1')
  })

  it('should filter chapters by status', () => {
    render(<ChapterListTable chapters={mockChapters} />)

    // 点击状态筛选按钮
    const filterButton = screen.getByRole('button', { name: /状态/ })
    fireEvent.click(filterButton)

    // 选择"已完成"
    const completedOption = screen.getByText('已完成')
    fireEvent.click(completedOption)

    // 应该只显示已完成的章节
    expect(screen.getByText('第一章：开端')).toBeTruthy()
    expect(screen.queryByText('第二章：修行')).toBeNull()
  })

  it('should search chapters by title', () => {
    render(<ChapterListTable chapters={mockChapters} />)

    const searchInput = screen.getByPlaceholderText(/搜索章节/)
    fireEvent.change(searchInput, { target: { value: '修行' } })

    // 应该只显示匹配的章节
    expect(screen.queryByText('第一章：开端')).toBeNull()
    expect(screen.getByText('第二章：修行')).toBeTruthy()
    expect(screen.queryByText('第三章：突破')).toBeNull()
  })
})
