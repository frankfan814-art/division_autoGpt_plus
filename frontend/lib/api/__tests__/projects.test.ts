/**
 * Projects API 客户端测试
 *
 * 测试项目 API 客户端的核心功能：
 * - 创建项目
 * - 获取项目列表
 * - 获取项目详情
 * - 更新项目
 * - 删除项目
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { createProject, getProjects, getProjectById, updateProject, deleteProject } from '../projects'

// Mock fetch
global.fetch = vi.fn()

describe('Projects API', () => {
  const mockToken = 'test-token-123'
  const mockHeaders = {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${mockToken}`
  }

  beforeEach(() => {
    vi.clearAllMocks()
    // 设置默认的 token
    localStorage.setItem('token', mockToken)
  })

  describe('createProject', () => {
    it('should create a project successfully', async () => {
      const mockProject = {
        id: '1',
        name: '测试修仙小说',
        target_chapters: 20,
        status: 'created'
      }

      ;(global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockProject
      })

      const result = await createProject({
        name: '测试修仙小说',
        target_chapters: 20
      })

      expect(result.name).toBe('测试修仙小说')
      expect(result.target_chapters).toBe(20)

      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/projects'),
        expect.objectContaining({
          method: 'POST',
          headers: mockHeaders
        })
      )
    })

    it('should handle API error', async () => {
      ;(global.fetch as any).mockResolvedValueOnce({
        ok: false,
        status: 400,
        json: async () => ({ message: '创建失败' })
      })

      await expect(
        createProject({ name: '', target_chapters: 20 })
      ).rejects.toThrow()
    })
  })

  describe('getProjects', () => {
    it('should fetch projects list', async () => {
      const mockProjects = [
        { id: '1', name: '项目1', target_chapters: 20 },
        { id: '2', name: '项目2', target_chapters: 30 }
      ]

      ;(global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockProjects
      })

      const result = await getProjects()

      expect(result).toHaveLength(2)
      expect(result[0].name).toBe('项目1')

      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/projects'),
        expect.objectContaining({
          method: 'GET',
          headers: mockHeaders
        })
      )
    })

    it('should support query parameters', async () => {
      ;(global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => []
      })

      await getProjects({ status: 'in_progress', page: 1 })

      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('status=in_progress&page=1'),
        expect.any(Object)
      )
    })
  })

  describe('getProjectById', () => {
    it('should fetch project by id', async () => {
      const mockProject = {
        id: '1',
        name: '测试项目',
        target_chapters: 20
      }

      ;(global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockProject
      })

      const result = await getProjectById('1')

      expect(result.id).toBe('1')
      expect(result.name).toBe('测试项目')
    })

    it('should handle not found error', async () => {
      ;(global.fetch as any).mockResolvedValueOnce({
        ok: false,
        status: 404
      })

      await expect(getProjectById('nonexistent')).rejects.toThrow()
    })
  })

  describe('updateProject', () => {
    it('should update project successfully', async () => {
      const mockUpdatedProject = {
        id: '1',
        name: '更新后的名称',
        target_chapters: 20
      }

      ;(global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockUpdatedProject
      })

      const result = await updateProject('1', {
        name: '更新后的名称'
      })

      expect(result.name).toBe('更新后的名称')

      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/projects/1'),
        expect.objectContaining({
          method: 'PUT',
          headers: mockHeaders
        })
      )
    })
  })

  describe('deleteProject', () => {
    it('should delete project successfully', async () => {
      ;(global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => ({ message: '删除成功' })
      })

      await expect(deleteProject('1')).resolves.not.toThrow()

      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/projects/1'),
        expect.objectContaining({
          method: 'DELETE',
          headers: mockHeaders
        })
      )
    })
  })
})
