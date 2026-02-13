/**
 * Common 组件导出索引
 *
 * 统一导出所有公共组件
 */

// 错误边界
export {
  ErrorBoundary,
  PageErrorBoundary,
  ComponentErrorBoundary,
  ErrorFallback,
} from "./ErrorBoundary";

// 其他公共组件
export { default as ConfirmDialog } from "./ConfirmDialog";
export { default as EmptyState } from "./EmptyState";
export { default as Placeholder } from "./Placeholder";
export { default as Section } from "./Section";
export { default as StatCard } from "./StatCard";
export { default as Toast } from "./Toast";
