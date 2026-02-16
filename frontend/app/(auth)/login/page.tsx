"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { setAuthToken } from "@/lib/api/client";

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setIsLoading(true);

    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8888/api/v1";
      const response = await fetch(`${apiUrl}/auth/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ username, password }),
      });

      const data = await response.json();

      if (data.success && data.data.accessToken) {
        // 存储 token 到 localStorage
        localStorage.setItem("auth_token", data.data.accessToken);
        // 同步到内存
        setAuthToken(data.data.accessToken);

        // 跳转到项目列表页
        router.push("/projects");
      } else {
        setError(data.message || "登录失败");
      }
    } catch (err) {
      setError("网络错误，请稍后重试");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-atmosphere flex items-center justify-center p-6">
      <div className="surface-card rounded-3xl p-10 max-w-md w-full shadow-card">
        <h1 className="text-2xl font-semibold text-shell">登录控制台</h1>
        <p className="text-sm text-muted mt-2">输入账号访问项目与引擎。</p>

        <form onSubmit={handleLogin} className="mt-6 space-y-4">
          <div className="space-y-2">
            <label className="text-xs uppercase tracking-widest text-muted">账号</label>
            <input
              className="w-full rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-shell outline-none focus:border-primary"
              placeholder="邮箱或用户名"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
            />
          </div>
          <div className="space-y-2">
            <label className="text-xs uppercase tracking-widest text-muted">密码</label>
            <input
              type="password"
              className="w-full rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-shell outline-none focus:border-primary"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>

          {error && (
            <div className="text-red-500 text-sm">{error}</div>
          )}

          <button
            type="submit"
            disabled={isLoading}
            className="w-full rounded-xl bg-ember text-ink py-3 font-semibold hover:bg-ember/90 disabled:opacity-50"
          >
            {isLoading ? "登录中..." : "登录"}
          </button>
        </form>

        <div className="mt-6 text-xs text-muted">
          <p>测试账号: testuser / test123456</p>
        </div>
      </div>
    </div>
  );
}
