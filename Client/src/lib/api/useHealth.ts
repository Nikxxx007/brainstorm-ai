"use client";

import { useQuery } from "@tanstack/react-query";
import { endpoints } from "@/lib/api/endpoints";
import { http } from "@/lib/api/client";
import type { HealthResponse } from "@/lib/types/api";

export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: () => http.get<HealthResponse>(endpoints.health),
    retry: 0
  });
}
