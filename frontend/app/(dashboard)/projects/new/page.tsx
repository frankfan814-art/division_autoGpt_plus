"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Topbar from "../../../../components/layout/Topbar";
import Section from "../../../../components/common/Section";
import Toast from "../../../../components/common/Toast";
import { createProject } from "../../../../lib/api/projects";
import { FolderOpen, Target, BookOpen, Sparkles } from "lucide-react";

const GENRES = [
  { value: "xuanhuan", label: "玄幻" },
  { value: "xianxia", label: "仙侠" },
  { value: "wuxia", label: "武侠" },
  { value: "qihuan", label: "奇幻" },
  { value: "dushi", label: "都市" },
  { value: "lishi", label: "历史" },
  { value: "junshi", label: "军事" },
  { value: "kehuan", label: "科幻" },
  { value: "youxi", label: "游戏" },
  { value: "tongren", label: "同人" },
];

const DEFAULT_TARGETS = {
  chapters: 200,
  words_per_chapter: 3000,
};

export default function NewProjectPage() {
  const router = useRouter();
  const [toast, setToast] = useState<{ message: string; type: "success" | "error" | "info" } | null>(null);
  const [creating, setCreating] = useState(false);

  // 表单状态
  const [projectName, setProjectName] = useState("");
  const [genre, setGenre] = useState("xuanhuan");
  const [targetChapters, setTargetChapters] = useState(DEFAULT_TARGETS.chapters);
  const [targetWordsPerChapter, setTargetWordsPerChapter] = useState(DEFAULT_TARGETS.words_per_chapter);
  const [description, setDescription] = useState("");
  const [restrictedZones, setRestrictedZones] = useState("");

  const targetWords = targetChapters * targetWordsPerChapter;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();

    if (!projectName.trim()) {
      setToast({ message: "请输入项目名称", type: "error" });
      return;
    }

    setCreating(true);
    try {
      const project = await createProject({
        name: projectName.trim(),
        genre,
        target_chapters: targetChapters,
        target_words_per_chapter: targetWordsPerChapter,
        description: description.trim() || null,
        restricted_zones: restrictedZones.trim()
          ? restrictedZones.split("\n").map((z) => z.trim()).filter(Boolean)
          : [],
      });

      setToast({ message: "项目创建成功，正在跳转...", type: "success" });

      // 延迟跳转以显示成功消息
      setTimeout(() => {
        router.push(`/projects/${project.id}`);
      }, 1000);
    } catch (error) {
      setToast({
        message: error instanceof Error ? error.message : "创建项目失败",
        type: "error",
      });
    } finally {
      setCreating(false);
    }
  }

  return (
    <div className="space-y-10">
      <Topbar
        title="新建项目"
        description="创建新的小说创作项目并初始化基础设定。"
      />

      <form onSubmit={handleSubmit} className="space-y-10">
        {/* 基本信息 */}
        <Section
          title="基本信息"
          description="定义项目的基本属性和创作目标。"
          icon={<FolderOpen className="h-5 w-5" />}
        >
          <div className="surface-card rounded-2xl p-6 shadow-card space-y-6">
            {/* 项目名称 */}
            <div className="space-y-2">
              <label className="text-xs uppercase tracking-widest text-muted flex items-center gap-2">
                <Sparkles className="h-4 w-4" />
                项目名称 *
              </label>
              <input
                type="text"
                value={projectName}
                onChange={(e) => setProjectName(e.target.value)}
                placeholder="例如：万古第一仙"
                className="w-full rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-shell outline-none focus:border-ember/50 transition-colors"
                disabled={creating}
              />
            </div>

            {/* 题材类型 */}
            <div className="space-y-2">
              <label className="text-xs uppercase tracking-widest text-muted">题材类型</label>
              <div className="grid grid-cols-5 gap-2">
                {GENRES.map((g) => (
                  <button
                    key={g.value}
                    type="button"
                    onClick={() => setGenre(g.value)}
                    className={`rounded-lg px-3 py-2 text-sm transition-colors ${
                      genre === g.value
                        ? "bg-ember text-ink font-semibold"
                        : "bg-white/5 text-muted hover:bg-white/10"
                    }`}
                    disabled={creating}
                  >
                    {g.label}
                  </button>
                ))}
              </div>
            </div>

            {/* 项目描述 */}
            <div className="space-y-2">
              <label className="text-xs uppercase tracking-widest text-muted">项目描述</label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="简要描述你的小说创意和核心设定..."
                rows={3}
                className="w-full rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-shell outline-none focus:border-ember/50 transition-colors resize-none"
                disabled={creating}
              />
            </div>

            {/* 禁区清单 */}
            <div className="space-y-2">
              <label className="text-xs uppercase tracking-widest text-muted">禁区清单（可选）</label>
              <textarea
                value={restrictedZones}
                onChange={(e) => setRestrictedZones(e.target.value)}
                placeholder="每行一个禁区，例如：&#10;过度暴力描写&#10;违法违规内容&#10;敏感政治话题"
                rows={4}
                className="w-full rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-shell font-mono text-sm outline-none focus:border-ember/50 transition-colors resize-none"
                disabled={creating}
              />
            </div>
          </div>
        </Section>

        {/* 创作目标 */}
        <Section
          title="创作目标"
          description="设定目标规模，系统将据此规划创作进度。"
          icon={<Target className="h-5 w-5" />}
        >
          <div className="surface-card rounded-2xl p-6 shadow-card space-y-6">
            <div className="grid grid-cols-2 gap-6">
              {/* 目标章节数 */}
              <div className="space-y-2">
                <label className="text-xs uppercase tracking-widest text-muted">目标章节数</label>
                <input
                  type="number"
                  value={targetChapters}
                  onChange={(e) => setTargetChapters(Math.max(1, parseInt(e.target.value) || 1))}
                  min={1}
                  className="w-full rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-shell outline-none focus:border-ember/50 transition-colors"
                  disabled={creating}
                />
              </div>

              {/* 每章目标字数 */}
              <div className="space-y-2">
                <label className="text-xs uppercase tracking-widest text-muted">每章目标字数</label>
                <input
                  type="number"
                  value={targetWordsPerChapter}
                  onChange={(e) => setTargetWordsPerChapter(Math.max(100, parseInt(e.target.value) || 100))}
                  min={100}
                  step={100}
                  className="w-full rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-shell outline-none focus:border-ember/50 transition-colors"
                  disabled={creating}
                />
              </div>
            </div>

            {/* 目标总字数 */}
            <div className="rounded-xl bg-moss/10 border border-moss/20 px-4 py-3 flex items-center justify-between">
              <span className="text-sm text-muted flex items-center gap-2">
                <BookOpen className="h-4 w-4" />
                目标总字数
              </span>
              <span className="text-xl font-semibold text-moss">
                {targetWords.toLocaleString()} 字
              </span>
            </div>

            {/* 预估时间 */}
            <div className="text-sm text-muted space-y-1">
              <p>• 按每章 3000 字计算，约需生成 {Math.ceil(targetWords / 3000)} 个章节</p>
              <p>• 预计总 Token 使用量：~{(targetWords * 2).toLocaleString()} tokens</p>
              <p>• 预估创作周期：{Math.ceil(targetChapters / 10)} 周（按每周 10 章计算）</p>
            </div>
          </div>
        </Section>

        {/* 提交按钮 */}
        <div className="flex justify-end gap-4">
          <button
            type="button"
            onClick={() => router.back()}
            className="rounded-full px-6 py-3 text-muted hover:text-shell transition-colors"
            disabled={creating}
          >
            取消
          </button>
          <button
            type="submit"
            disabled={creating || !projectName.trim()}
            className="rounded-full bg-ember px-8 py-3 font-semibold text-ink hover:bg-ember/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
          >
            {creating ? (
              <>
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-ink/30 border-t-ink" />
                创建中...
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4" />
                创建项目
              </>
            )}
          </button>
        </div>
      </form>

      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
}
