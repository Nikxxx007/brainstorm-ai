import { endpoints } from "@/lib/api/endpoints";
import { http } from "@/lib/api/client";
import type {
  KnowledgeIndexInput,
  KnowledgeIndexResponse,
  KnowledgeSearchInput,
  KnowledgeSearchResponse
} from "@/lib/types/api";

export function indexKnowledge(input: KnowledgeIndexInput) {
  return http.post<KnowledgeIndexResponse, KnowledgeIndexInput>(endpoints.indexKnowledge, input);
}

export function searchKnowledge(input: KnowledgeSearchInput) {
  return http.post<KnowledgeSearchResponse, KnowledgeSearchInput>(endpoints.searchKnowledge, input);
}
