/**
 * ErrorBoundary 组件
 *
 * 用于捕获子组件树中的 JavaScript 错误，记录错误并显示备用 UI
 */

"use client";

import React, { Component, ErrorInfo, ReactNode } from "react";

// ========== 类型定义 ==========

interface ErrorBoundaryProps {
  children: ReactNode;
  fallback?: ReactNode | ((error: Error, reset: () => void) => ReactNode);
  onError?: (error: Error, errorInfo: ErrorInfo) => void;
  onReset?: () => void;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
  errorInfo: ErrorInfo | null;
}

// ========== ErrorBoundary 类组件 ==========

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = {
      hasError: false,
      error: null,
      errorInfo: null,
    };
  }

  static getDerivedStateFromError(error: Error): Partial<ErrorBoundaryState> {
    return {
      hasError: true,
      error,
    };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo): void {
    // 更新状态以包含组件堆栈信息
    this.setState({
      errorInfo,
    });

    // 调用外部错误处理回调
    this.props.onError?.(error, errorInfo);

    // 记录错误到控制台
    console.error("ErrorBoundary caught an error:", error);
    console.error("Component stack:", errorInfo.componentStack);
  }

  handleReset = (): void => {
    this.setState({
      hasError: false,
      error: null,
      errorInfo: null,
    });
    this.props.onReset?.();
  };

  render(): ReactNode {
    const { hasError, error } = this.state;
    const { children, fallback } = this.props;

    if (hasError && error) {
      // 如果提供了自定义 fallback
      if (fallback) {
        if (typeof fallback === "function") {
          return fallback(error, this.handleReset);
        }
        return fallback;
      }

      // 默认的错误 UI
      return <ErrorFallback error={error} onReset={this.handleReset} />;
    }

    return children;
  }
}

// ========== ErrorFallback 组件 ==========

interface ErrorFallbackProps {
  error: Error;
  onReset?: () => void;
  showDetails?: boolean;
}

export function ErrorFallback({ error, onReset, showDetails = false }: ErrorFallbackProps) {
  return (
    <div className="flex flex-col items-center justify-center min-h-[300px] p-8 bg-red-50 rounded-2xl border border-red-200">
      {/* 错误图标 */}
      <div className="w-16 h-16 mb-4 flex items-center justify-center bg-red-100 rounded-full">
        <svg
          className="w-8 h-8 text-red-500"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
          />
        </svg>
      </div>

      {/* 错误标题 */}
      <h3 className="text-lg font-semibold text-red-800 mb-2">
        出现了一些问题
      </h3>

      {/* 错误消息 */}
      <p className="text-sm text-red-600 mb-4 text-center max-w-md">
        {error.message || "组件渲染时发生未知错误"}
      </p>

      {/* 错误详情（可选显示） */}
      {showDetails && (
        <details className="mb-4 w-full max-w-md">
          <summary className="cursor-pointer text-sm text-red-500 hover:text-red-700">
            查看详细信息
          </summary>
          <pre className="mt-2 p-3 bg-red-100 rounded-lg text-xs text-red-800 overflow-auto max-h-40">
            {error.stack}
          </pre>
        </details>
      )}

      {/* 操作按钮 */}
      <div className="flex gap-3">
        {onReset && (
          <button
            onClick={onReset}
            className="px-4 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600 transition-colors text-sm font-medium"
          >
            重试
          </button>
        )}
        <button
          onClick={() => window.location.reload()}
          className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 transition-colors text-sm font-medium"
        >
          刷新页面
        </button>
      </div>
    </div>
  );
}

// ========== 页面级错误边界包装器 ==========

interface PageErrorBoundaryProps {
  children: ReactNode;
  pageName?: string;
}

export function PageErrorBoundary({ children, pageName = "页面" }: PageErrorBoundaryProps) {
  return (
    <ErrorBoundary
      onError={(error, errorInfo) => {
        // 可以在这里上报错误到监控系统
        console.error(`[${pageName}] Error:`, error);
        console.error("Component stack:", errorInfo.componentStack);
      }}
      fallback={(error, reset) => (
        <div className="min-h-[400px] flex flex-col items-center justify-center p-8">
          <ErrorFallback error={error} onReset={reset} showDetails={process.env.NODE_ENV === "development"} />
        </div>
      )}
    >
      {children}
    </ErrorBoundary>
  );
}

// ========== 组件级错误边界包装器 ==========

interface ComponentErrorBoundaryProps {
  children: ReactNode;
  componentName?: string;
  fallback?: ReactNode;
}

export function ComponentErrorBoundary({
  children,
  componentName = "组件",
  fallback,
}: ComponentErrorBoundaryProps) {
  return (
    <ErrorBoundary
      onError={(error, errorInfo) => {
        console.error(`[${componentName}] Error:`, error);
      }}
      fallback={
        fallback || (
          <div className="p-4 bg-red-50 rounded-lg border border-red-200 text-sm text-red-600">
            {componentName}加载失败
          </div>
        )
      }
    >
      {children}
    </ErrorBoundary>
  );
}

export default ErrorBoundary;
