/**
 * API 客户端核心模块
 *
 * 提供统一的 HTTP 请求封装、错误处理和响应解析
 */

import type { ApiResponse, ApiErrorResponse, PaginatedResponse } from "./types";

// ========== 常量定义 ==========

const DEFAULT_BASE = "http://localhost:8080/api/v1";

/**
 * 环境变量名称 - 统一使用 NEXT_PUBLIC_API_URL
 * @deprecated 不要使用 NEXT_PUBLIC_API_BASE，请迁移到 NEXT_PUBLIC_API_URL
 */
const ENV_API_URL = "NEXT_PUBLIC_API_URL";

// ========== 错误类定义 ==========

/**
 * API 错误类
 *
 * 封装 API 请求失败时的错误信息，包括：
 * - 错误码：用于程序化识别错误类型
 * - 错误消息：人类可读的错误描述
 * - HTTP 状态码：HTTP 响应状态
 * - 详细信息：额外的错误上下文
 */
export class ApiError extends Error {
  /** 错误码，用于程序化识别错误类型 */
  readonly code: string;

  /** HTTP 状态码 */
  readonly status: number;

  /** 详细错误信息 */
  readonly details?: Record<string, unknown>;

  /** 请求 ID，用于追踪 */
  readonly requestId?: string;

  constructor(
    code: string,
    message: string,
    status: number,
    details?: Record<string, unknown>,
    requestId?: string
  ) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.details = details;
    this.requestId = requestId;

    // 确保原型链正确（TypeScript 编译到 ES5 时需要）
    Object.setPrototypeOf(this, ApiError.prototype);
  }

  /**
   * 判断是否为网络错误
   */
  get isNetworkError(): boolean {
    return this.code === "NETWORK_ERROR";
  }

  /**
   * 判断是否为认证错误
   */
  get isAuthError(): boolean {
    return this.status === 401 || this.code === "UNAUTHORIZED";
  }

  /**
   * 判断是否为权限错误
   */
  get isForbidden(): boolean {
    return this.status === 403 || this.code === "FORBIDDEN";
  }

  /**
   * 判断是否为资源不存在错误
   */
  get isNotFound(): boolean {
    return this.status === 404 || this.code === "NOT_FOUND";
  }

  /**
   * 判断是否为服务器错误
   */
  get isServerError(): boolean {
    return this.status >= 500;
  }

  /**
   * 判断是否为客户端错误
   */
  get isClientError(): boolean {
    return this.status >= 400 && this.status < 500;
  }

  /**
   * 格式化错误信息用于日志或显示
   */
  toFormattedString(): string {
    let msg = `[${this.code}] ${this.message}`;
    if (this.requestId) {
      msg += ` (requestId: ${this.requestId})`;
    }
    if (this.details && Object.keys(this.details).length > 0) {
      msg += `\nDetails: ${JSON.stringify(this.details, null, 2)}`;
    }
    return msg;
  }
}

// ========== HTTP 状态码到错误码映射 ==========

/**
 * HTTP 状态码到错误码的映射
 */
const HTTP_STATUS_CODE_MAP: Record<number, string> = {
  400: "BAD_REQUEST",
  401: "UNAUTHORIZED",
  403: "FORBIDDEN",
  404: "NOT_FOUND",
  405: "METHOD_NOT_ALLOWED",
  408: "REQUEST_TIMEOUT",
  409: "CONFLICT",
  422: "UNPROCESSABLE_ENTITY",
  429: "RATE_LIMITED",
  500: "INTERNAL_SERVER_ERROR",
  502: "BAD_GATEWAY",
  503: "SERVICE_UNAVAILABLE",
  504: "GATEWAY_TIMEOUT",
};

// ========== 工具函数 ==========

/**
 * 获取 API 基础 URL
 *
 * 优先级：
 * 1. 环境变量 NEXT_PUBLIC_API_URL
 * 2. 默认值 DEFAULT_BASE
 */
export function getApiBase(): string {
  const envUrl = process.env.NEXT_PUBLIC_API_URL;
  if (envUrl) {
    return envUrl.replace(/\/$/, "");
  }
  return DEFAULT_BASE;
}

/**
 * @deprecated 使用 getApiBase() 替代
 */
export const apiBase = getApiBase;

// ========== 认证 Token 管理 ==========

let authToken: string | null = null;

/**
 * 设置认证 Token
 */
export function setAuthToken(token: string | null): void {
  authToken = token;
}

/**
 * 获取当前认证 Token
 */
export function getAuthToken(): string | null {
  // 优先使用内存中的 token，其次尝试 localStorage（仅客户端）
  if (authToken) {
    return authToken;
  }
  if (typeof window !== "undefined") {
    return localStorage.getItem("auth_token");
  }
  return null;
}

// ========== 请求拦截器类型 ==========

export interface RequestInterceptor {
  (url: string, options: RequestInit): Promise<{ url: string; options: RequestInit }> | { url: string; options: RequestInit };
}

export interface ResponseInterceptor<T = unknown> {
  (response: T, url: string): Promise<T> | T;
}

export interface ErrorInterceptor {
  (error: ApiError, url: string): Promise<void> | void;
}

// 拦截器存储
const requestInterceptors: RequestInterceptor[] = [];
const responseInterceptors: ResponseInterceptor[] = [];
const errorInterceptors: ErrorInterceptor[] = [];

/**
 * 添加请求拦截器
 */
export function addRequestInterceptor(interceptor: RequestInterceptor): () => void {
  requestInterceptors.push(interceptor);
  return () => {
    const index = requestInterceptors.indexOf(interceptor);
    if (index > -1) {
      requestInterceptors.splice(index, 1);
    }
  };
}

/**
 * 添加响应拦截器
 */
export function addResponseInterceptor<T>(interceptor: ResponseInterceptor<T>): () => void {
  responseInterceptors.push(interceptor as ResponseInterceptor);
  return () => {
    const index = responseInterceptors.indexOf(interceptor as ResponseInterceptor);
    if (index > -1) {
      responseInterceptors.splice(index, 1);
    }
  };
}

/**
 * 添加错误拦截器
 */
export function addErrorInterceptor(interceptor: ErrorInterceptor): () => void {
  errorInterceptors.push(interceptor);
  return () => {
    const index = errorInterceptors.indexOf(interceptor);
    if (index > -1) {
      errorInterceptors.splice(index, 1);
    }
  };
}

// ========== 核心 API 请求函数 ==========

/**
 * 发起 API 请求
 *
 * @param path - API 路径（相对路径，会自动拼接基础 URL）
 * @param options - fetch 选项
 * @returns 解析后的响应数据
 * @throws ApiError 当请求失败时抛出
 *
 * @example
 * ```typescript
 * // GET 请求
 * const data = await apiFetch<ApiResponse<User>>('/users/123');
 *
 * // POST 请求
 * const result = await apiFetch<ApiResponse<User>>('/users', {
 *   method: 'POST',
 *   body: JSON.stringify({ name: 'John' }),
 * });
 * ```
 */
export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  let url = `${getApiBase()}${path}`;
  let fetchOptions: RequestInit = {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    cache: "no-store",
  };

  // 自动添加认证头
  const token = getAuthToken();
  if (token) {
    fetchOptions.headers = {
      ...fetchOptions.headers,
      Authorization: `Bearer ${token}`,
    };
  }

  // 执行请求拦截器
  for (const interceptor of requestInterceptors) {
    const result = await interceptor(url, fetchOptions);
    url = result.url;
    fetchOptions = result.options;
  }

  let response: Response;
  try {
    response = await fetch(url, fetchOptions);
  } catch (networkError) {
    // 网络错误处理
    const apiError = new ApiError(
      "NETWORK_ERROR",
      networkError instanceof Error ? networkError.message : "网络请求失败",
      0,
      { originalError: String(networkError) }
    );

    // 执行错误拦截器
    for (const interceptor of errorInterceptors) {
      await interceptor(apiError, url);
    }

    throw apiError;
  }

  // 非 2xx 响应处理
  if (!response.ok) {
    let errorMessage = "请求失败";
    let errorCode = HTTP_STATUS_CODE_MAP[response.status] || "UNKNOWN_ERROR";
    let errorDetails: Record<string, unknown> | undefined;
    let requestId: string | undefined;

    // 尝试解析错误响应体
    try {
      const contentType = response.headers.get("content-type");
      if (contentType?.includes("application/json")) {
        const errorData: ApiErrorResponse = await response.json();
        errorMessage = errorData.message || errorData.error || errorMessage;
        errorCode = errorData.code || errorCode;
        errorDetails = errorData.details;
        requestId = errorData.requestId;
      } else {
        // 非 JSON 响应，使用文本
        const text = await response.text();
        if (text) {
          errorMessage = text;
        }
      }
    } catch {
      // 解析失败，使用默认错误消息
      errorMessage = `HTTP ${response.status}: ${response.statusText || "请求失败"}`;
    }

    // 从响应头获取 requestId（如果响应体中没有）
    if (!requestId) {
      requestId = response.headers.get("x-request-id") || undefined;
    }

    const apiError = new ApiError(
      errorCode,
      errorMessage,
      response.status,
      errorDetails,
      requestId
    );

    // 执行错误拦截器
    for (const interceptor of errorInterceptors) {
      await interceptor(apiError, url);
    }

    throw apiError;
  }

  // 解析成功响应
  let data: T;
  try {
    data = await response.json() as T;
  } catch (parseError) {
    throw new ApiError(
      "PARSE_ERROR",
      "响应解析失败",
      response.status,
      { originalError: String(parseError) }
    );
  }

  // 执行响应拦截器
  let processedData = data;
  for (const interceptor of responseInterceptors) {
    processedData = await interceptor(processedData, url) as T;
  }

  return processedData;
}

// ========== 便捷方法 ==========

/**
 * 带回退值的 API 请求
 *
 * 当请求失败时返回回退值而不是抛出错误
 *
 * @param path - API 路径
 * @param fallback - 回退值
 * @param options - fetch 选项
 * @returns 响应数据或回退值
 */
export async function safeApiFetch<T>(
  path: string,
  fallback: T,
  options: RequestInit = {},
): Promise<T> {
  try {
    return await apiFetch<T>(path, options);
  } catch (error) {
    if (error instanceof ApiError) {
      console.warn(`API fallback for ${path}:`, error.toFormattedString());
    } else {
      console.warn(`API fallback for ${path}:`, error);
    }
    return fallback;
  }
}

/**
 * 从 ApiResponse 中提取 data 字段
 */
export function unwrap<T>(response: ApiResponse<T>): T {
  return response.data;
}

/**
 * 从 PaginatedResponse 中提取 items 数组
 */
export function unwrapList<T>(response: PaginatedResponse<T>): T[] {
  return response.items;
}

// ========== HTTP 方法快捷函数 ==========

/**
 * GET 请求
 */
export async function apiGet<T>(path: string, options: Omit<RequestInit, "method" | "body"> = {}): Promise<T> {
  return apiFetch<T>(path, { ...options, method: "GET" });
}

/**
 * POST 请求
 */
export async function apiPost<T>(path: string, body?: unknown, options: Omit<RequestInit, "method" | "body"> = {}): Promise<T> {
  return apiFetch<T>(path, {
    ...options,
    method: "POST",
    body: body ? JSON.stringify(body) : undefined,
  });
}

/**
 * PUT 请求
 */
export async function apiPut<T>(path: string, body?: unknown, options: Omit<RequestInit, "method" | "body"> = {}): Promise<T> {
  return apiFetch<T>(path, {
    ...options,
    method: "PUT",
    body: body ? JSON.stringify(body) : undefined,
  });
}

/**
 * PATCH 请求
 */
export async function apiPatch<T>(path: string, body?: unknown, options: Omit<RequestInit, "method" | "body"> = {}): Promise<T> {
  return apiFetch<T>(path, {
    ...options,
    method: "PATCH",
    body: body ? JSON.stringify(body) : undefined,
  });
}

/**
 * DELETE 请求
 */
export async function apiDelete<T>(path: string, options: Omit<RequestInit, "method"> = {}): Promise<T> {
  return apiFetch<T>(path, { ...options, method: "DELETE" });
}
