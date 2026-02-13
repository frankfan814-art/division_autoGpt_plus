"use client";

import { PageErrorBoundary } from "../../components/common/ErrorBoundary";
import Sidebar from "../../components/layout/Sidebar";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-atmosphere text-shell">
      <div className="flex">
        <Sidebar />
        <main className="flex-1 px-6 py-10 lg:px-10">
          <PageErrorBoundary pageName="仪表盘">
            {children}
          </PageErrorBoundary>
        </main>
      </div>
    </div>
  );
}
