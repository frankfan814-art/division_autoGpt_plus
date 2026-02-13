export default function LoginPage() {
  return (
    <div className="min-h-screen bg-atmosphere flex items-center justify-center p-6">
      <div className="surface-card rounded-3xl p-10 max-w-md w-full shadow-card">
        <h1 className="text-2xl font-semibold text-shell">登录控制台</h1>
        <p className="text-sm text-muted mt-2">输入账号访问项目与引擎。</p>
        <form className="mt-6 space-y-4">
          <div className="space-y-2">
            <label className="text-xs uppercase tracking-widest text-muted">账号</label>
            <input
              className="w-full rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-shell outline-none"
              placeholder="邮箱或用户名"
            />
          </div>
          <div className="space-y-2">
            <label className="text-xs uppercase tracking-widest text-muted">密码</label>
            <input
              type="password"
              className="w-full rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-shell outline-none"
              placeholder="••••••••"
            />
          </div>
          <button
            type="button"
            className="w-full rounded-xl bg-ember text-ink py-3 font-semibold"
          >
            登录
          </button>
        </form>
      </div>
    </div>
  );
}
