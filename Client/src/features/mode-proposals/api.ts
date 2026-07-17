import { endpoints } from "@/lib/api/endpoints";
import { http } from "@/lib/api/client";
import type { GeneratedModeConfig, ModeProposal, ModeProposalAccepted } from "@/lib/types/api";

export interface CreateModeProposalInput {
  project_id: string;
  input_prompt: string;
}

export interface UpdateModeProposalInput {
  mode_config: GeneratedModeConfig;
}

export interface RegenerateModeProposalInput {
  feedback?: string | null;
}

export interface AcceptModeProposalInput {
  mode_config?: GeneratedModeConfig;
}

export function createModeProposal(input: CreateModeProposalInput) {
  return http.post<ModeProposal, CreateModeProposalInput>(endpoints.modeProposals, input);
}

export function updateModeProposal(proposalId: string, input: UpdateModeProposalInput) {
  return http.patch<ModeProposal, UpdateModeProposalInput>(endpoints.modeProposal(proposalId), input);
}

export function regenerateModeProposal(proposalId: string, input: RegenerateModeProposalInput) {
  return http.post<ModeProposal, RegenerateModeProposalInput>(
    endpoints.regenerateModeProposal(proposalId),
    input
  );
}

export function acceptModeProposal(proposalId: string, input: AcceptModeProposalInput = {}) {
  return http.post<ModeProposalAccepted, AcceptModeProposalInput>(
    endpoints.acceptModeProposal(proposalId),
    input
  );
}
