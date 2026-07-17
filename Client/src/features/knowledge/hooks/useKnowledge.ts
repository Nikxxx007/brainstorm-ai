"use client";

import { useMutation } from "@tanstack/react-query";
import { indexKnowledge, searchKnowledge } from "@/features/knowledge/api";
import type { KnowledgeIndexInput, KnowledgeSearchInput } from "@/lib/types/api";

export function useIndexKnowledge() {
  return useMutation({
    mutationFn: (input: KnowledgeIndexInput) => indexKnowledge(input)
  });
}

export function useSearchKnowledge() {
  return useMutation({
    mutationFn: (input: KnowledgeSearchInput) => searchKnowledge(input)
  });
}
