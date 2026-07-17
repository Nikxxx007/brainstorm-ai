"use client";

import { PanelLeftClose, PanelLeftOpen } from "lucide-react";
import { Button } from "@/components/ui/button";
import { LeftSidebar } from "@/components/layout/LeftSidebar";
import { TopBar } from "@/components/layout/TopBar";
import { cn } from "@/lib/utils/cn";
import { useWorkspaceStore } from "@/stores/workspace-store";

export function AppShell({ children }: { children: React.ReactNode }) {
  const { leftSidebarCollapsed, toggleLeftSidebar } = useWorkspaceStore();

  return (
    <div className="min-h-screen">
      <LeftSidebar collapsed={leftSidebarCollapsed} />
      <div
        className={cn(
          "min-h-screen transition-[padding] duration-200",
          leftSidebarCollapsed ? "pl-[76px]" : "pl-[280px]"
        )}
      >
        <TopBar
          sidebarToggle={
            <Button
              aria-label={leftSidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
              size="icon"
              variant="ghost"
              onClick={toggleLeftSidebar}
            >
              {leftSidebarCollapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
            </Button>
          }
        />
        <main className="mx-auto w-full max-w-[1540px] px-5 py-6 lg:px-8">{children}</main>
      </div>
    </div>
  );
}
