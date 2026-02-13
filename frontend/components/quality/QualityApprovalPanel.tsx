/**
 * 质量审批面板组件
 *
 * 提供质量报告的审批操作界面
 */

"use client";

import { useState } from "react";
import {
  approveQualityReport,
  rejectQualityReport,
  type QualityReportDetail,
} from "@/lib/api/quality-review";

interface QualityApprovalPanelProps {
  report: QualityReportDetail;
  onApprovalChange?: (report: QualityReportDetail) => void;
}

type ApprovalAction = "approve" | "reject" | null;

export default function QualityApprovalPanel({
  report,
  onApprovalChange,
}: QualityApprovalPanelProps) {
  const [action, setAction] = useState<ApprovalAction>(null);
  const [notes, setNotes] = useState("");
  const [reason, setReason] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async () => {
    setIsSubmitting(true);
    setError(null);

    try {
      let updatedReport: QualityReportDetail;

      if (action === "approve") {
        updatedReport = await approveQualityReport(report.id, { notes });
      } else if (action === "reject") {
        if (!reason.trim()) {
          setError("请输入拒绝原因");
          setIsSubmitting(false);
          return;
        }
        updatedReport = await rejectQualityReport(report.id, { reason });
      } else {
        return;
      }

      // 通知父组件
      onApprovalChange?.(updatedReport);

      // 重置表单
      setAction(null);
      setNotes("");
      setReason("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "操作失败");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleCancel = () => {
    setAction(null);
    setNotes("");
    setReason("");
    setError(null);
  };

  // ========== 渲染 ==========

  return (
    <div className="surface-card rounded-2xl p-6 shadow-card">
      {/* 当前状态 */}
      <div className="mb-6">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold">审批操作</h3>

          {/* 状态徽章 */}
          <div
            className={`px-3 py-1 rounded-full text-sm font-medium ${
              report.approvalStatus === "approved"
                ? "bg-green-100 text-green-700"
                : report.approvalStatus === "rejected"
                ? "bg-red-100 text-red-700"
                : "bg-amber-100 text-amber-700"
            }`}
          >
            {report.approvalStatus === "approved" && "已批准"}
            {report.approvalStatus === "rejected" && "已拒绝"}
            {(!report.approvalStatus || report.approvalStatus === "pending") && "待审批"}
          </div>
        </div>

        {/* 状态信息 */}
        {report.approvalStatus === "approved" && report.approvedBy && (
          <div className="mt-2 text-sm text-muted">
            由 {report.approvedBy} 于{" "}
            {report.approvedAt
              ? new Date(report.approvedAt).toLocaleString()
              : ""}{" "}
            批准
            {report.approvalNotes && (
              <span className="ml-2">备注: {report.approvalNotes}</span>
            )}
          </div>
        )}

        {report.approvalStatus === "rejected" && report.rejectedBy && (
          <div className="mt-2 text-sm text-muted">
            由 {report.rejectedBy} 于{" "}
            {report.rejectedAt
              ? new Date(report.rejectedAt).toLocaleString()
              : ""}{" "}
            拒绝
            {report.rejectionReason && (
              <span className="ml-2">原因: {report.rejectionReason}</span>
            )}
          </div>
        )}
      </div>

      {/* 待审批时的操作界面 */}
      {!report.approvalStatus || report.approvalStatus === "pending" ? (
        <div className="space-y-4">
          {!action ? (
            // 操作按钮
            <div className="flex gap-3">
              <button
                onClick={() => setAction("approve")}
                disabled={!report.isPassed}
                className="flex-1 py-3 px-4 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                ✓ 批准
              </button>
              <button
                onClick={() => setAction("reject")}
                className="flex-1 py-3 px-4 bg-red-600 text-white rounded-lg font-medium hover:bg-red-700 transition-colors"
              >
                ✗ 拒绝
              </button>
            </div>
          ) : (
            // 审批表单
            <div className="space-y-4">
              {action === "approve" ? (
                // 批准表单
                <div>
                  <label className="block text-sm font-medium mb-2">
                    批准备注（可选）
                  </label>
                  <textarea
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="添加审批意见..."
                    rows={3}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent"
                  />
                </div>
              ) : (
                // 拒绝表单
                <div>
                  <label className="block text-sm font-medium mb-2">
                    拒绝原因 <span className="text-red-500">*</span>
                  </label>
                  <textarea
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    placeholder="请说明拒绝原因..."
                    rows={3}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-transparent"
                  />
                  {!reason.trim() && error && (
                    <p className="mt-1 text-sm text-red-500">{error}</p>
                  )}
                </div>
              )}

              {/* 错误信息 */}
              {error && !reason.trim() && (
                <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-600">
                  {error}
                </div>
              )}

              {/* 操作按钮 */}
              <div className="flex gap-3">
                <button
                  onClick={handleSubmit}
                  disabled={isSubmitting || (action === "reject" && !reason.trim())}
                  className={`flex-1 py-2 px-4 rounded-lg font-medium transition-colors ${
                    action === "approve"
                      ? "bg-green-600 text-white hover:bg-green-700"
                      : "bg-red-600 text-white hover:bg-red-700"
                  } disabled:opacity-50 disabled:cursor-not-allowed`}
                >
                  {isSubmitting ? "提交中..." : action === "approve" ? "确认批准" : "确认拒绝"}
                </button>
                <button
                  onClick={handleCancel}
                  disabled={isSubmitting}
                  className="flex-1 py-2 px-4 border border-gray-300 rounded-lg font-medium hover:bg-gray-50 transition-colors"
                >
                  取消
                </button>
              </div>
            </div>
          )}

          {/* 质量提示 */}
          {report.isPassed ? (
            <div className="p-3 bg-green-50 border border-green-200 rounded-lg text-sm">
              <p className="font-medium text-green-800">质量检查通过</p>
              <p className="text-green-700 mt-1">
                该章节已通过所有质量检查，可以批准发布
              </p>
            </div>
          ) : (
            <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-sm">
              <p className="font-medium text-amber-800">质量检查未通过</p>
              <p className="text-amber-700 mt-1">
                该章节存在质量问题，建议拒绝后重新生成或手动修改
              </p>

              {/* 问题列表 */}
              {report.issues && report.issues.length > 0 && (
                <details className="mt-2">
                  <summary className="cursor-pointer text-amber-800">
                    查看问题列表
                  </summary>
                  <ul className="mt-2 space-y-1">
                    {report.issues.map((issue, idx) => (
                      <li
                        key={idx}
                        className="text-xs p-2 bg-white rounded border border-amber-200"
                      >
                        <span className="font-medium">{issue.type}:</span>{" "}
                        {issue.description}
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </div>
          )}
        </div>
      ) : (
        // 已审批状态显示
        <div className="text-sm text-muted">
          <p>
            {report.approvalStatus === "approved"
              ? "该章节已批准，可以进行后续操作"
              : "该章节已被拒绝，需要重新生成或修改"}
          </p>

          {/* 拒绝后的操作建议 */}
          {report.approvalStatus === "rejected" && (
            <div className="mt-4 p-3 bg-blue-50 border border-blue-200 rounded-lg">
              <p className="font-medium text-blue-800 mb-2">建议操作：</p>
              <ul className="space-y-1 text-blue-700">
                <li>• 检查拒绝原因，修复问题后重新提交</li>
                <li>• 或使用"重新生成"功能生成新版本</li>
                <li>• 严重问题可能需要调整项目设定</li>
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
