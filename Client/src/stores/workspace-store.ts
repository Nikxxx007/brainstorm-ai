"use client";

import { create } from "zustand";

interface WorkspaceState {
  leftSidebarCollapsed: boolean;
  rightPanelCollapsed: boolean;
  toggleLeftSidebar: () => void;
  toggleRightPanel: () => void;
}

export const useWorkspaceStore = create<WorkspaceState>((set) => ({
  leftSidebarCollapsed: false,
  rightPanelCollapsed: false,
  toggleLeftSidebar: () =>
    set((state) => ({ leftSidebarCollapsed: !state.leftSidebarCollapsed })),
  toggleRightPanel: () => set((state) => ({ rightPanelCollapsed: !state.rightPanelCollapsed }))
}));
