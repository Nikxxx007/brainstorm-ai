"use client";

import { useQuery } from "@tanstack/react-query";
import { getMode, getModes } from "@/features/modes/api";

export const modeKeys = {
  all: ["modes"] as const,
  detail: (modeKey: string) => ["modes", modeKey] as const
};

export function useModes() {
  return useQuery({
    queryKey: modeKeys.all,
    queryFn: getModes
  });
}

export function useMode(modeKey?: string) {
  return useQuery({
    queryKey: modeKeys.detail(modeKey ?? ""),
    queryFn: () => getMode(modeKey!),
    enabled: Boolean(modeKey)
  });
}
