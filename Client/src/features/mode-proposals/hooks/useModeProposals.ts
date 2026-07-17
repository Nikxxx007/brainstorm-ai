"use client";

import { useMutation } from "@tanstack/react-query";
import {
  acceptModeProposal,
  createModeProposal,
  regenerateModeProposal,
  updateModeProposal,
  type AcceptModeProposalInput,
  type CreateModeProposalInput,
  type RegenerateModeProposalInput,
  type UpdateModeProposalInput
} from "@/features/mode-proposals/api";

export function useCreateModeProposal() {
  return useMutation({
    mutationFn: (input: CreateModeProposalInput) => createModeProposal(input)
  });
}

export function useUpdateModeProposal(proposalId?: string) {
  return useMutation({
    mutationFn: (input: UpdateModeProposalInput) => updateModeProposal(proposalId!, input)
  });
}

export function useRegenerateModeProposal(proposalId?: string) {
  return useMutation({
    mutationFn: (input: RegenerateModeProposalInput) => regenerateModeProposal(proposalId!, input)
  });
}

export function useAcceptModeProposal(proposalId?: string) {
  return useMutation({
    mutationFn: (input: AcceptModeProposalInput) => acceptModeProposal(proposalId!, input)
  });
}
