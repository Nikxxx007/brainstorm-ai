"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Loader2, Play } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { ErrorState } from "@/components/layout/ErrorState";
import { LoadingState } from "@/components/layout/LoadingState";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { ModeProposalReview } from "@/features/mode-proposals/components/ModeProposalReview";
import {
  useAcceptModeProposal,
  useCreateModeProposal,
  useRegenerateModeProposal,
  useUpdateModeProposal
} from "@/features/mode-proposals/hooks/useModeProposals";
import { ModeSelector } from "@/features/modes/components/ModeSelector";
import { ModeDetails } from "@/features/modes/components/ModeDetails";
import { useModes } from "@/features/modes/hooks/useModes";
import { useProject } from "@/features/projects/hooks/useProjects";
import { useCreateRun, useStartRun } from "@/features/runs/hooks/useRuns";
import { ApiError } from "@/lib/api/client";
import type { GeneratedModeConfig, ModeProposal } from "@/lib/types/api";

const runSchema = z.object({
  mode_key: z.string().min(1, "Choose a workflow mode."),
  input_prompt: z.string().min(10, "Prompt must be at least 10 characters.")
});

type NewRunValues = z.infer<typeof runSchema>;
type AutoModeState =
  | "idle"
  | "creatingProposal"
  | "reviewingProposal"
  | "savingEdits"
  | "regeneratingProposal"
  | "acceptingProposal"
  | "startingRun"
  | "error";

function getRunId(response: { id?: string; run_id?: string }) {
  return response.run_id ?? response.id;
}

function getFriendlyAutoModeError(error: unknown) {
  if (error instanceof ApiError) {
    switch (error.code) {
      case "AUTO_MODE_PROPOSAL_REQUIRED":
        return "Auto mode needs a generated workflow proposal before a run can be created.";
      case "MODE_PROPOSAL_NOT_FOUND":
        return "This generated mode proposal no longer exists. Generate a new proposal.";
      case "MODE_PROPOSAL_LOCKED":
        return "This generated mode has already been accepted and cannot be edited or regenerated.";
      case "INVALID_MODE_PROPOSAL":
        return "This generated mode does not match the current project or prompt. Generate a new proposal.";
      case "LLM_PROVIDER_ERROR":
        return "The LLM provider could not generate the mode. Check the backend provider settings and try again.";
      default:
        return error.message;
    }
  }

  return error instanceof Error ? error.message : "Could not complete auto mode flow.";
}

export function NewRunForm({
  projectId,
  initialModeKey,
  initialPrompt
}: {
  projectId: string;
  initialModeKey?: string;
  initialPrompt?: string;
}) {
  const router = useRouter();
  const projectQuery = useProject(projectId);
  const modesQuery = useModes();
  const createRun = useCreateRun();
  const startRun = useStartRun();
  const createProposal = useCreateModeProposal();
  const [proposal, setProposal] = useState<ModeProposal | null>(null);
  const updateProposal = useUpdateModeProposal(proposal?.id);
  const regenerateProposal = useRegenerateModeProposal(proposal?.id);
  const acceptProposal = useAcceptModeProposal(proposal?.id);
  const [stage, setStage] = useState<string | null>(null);
  const [autoModeState, setAutoModeState] = useState<AutoModeState>("idle");
  const [formError, setFormError] = useState<string | null>(null);

  const form = useForm<NewRunValues>({
    resolver: zodResolver(runSchema),
    defaultValues: {
      mode_key: initialModeKey ?? "",
      input_prompt: initialPrompt ?? ""
    }
  });
  const selectedModeKey = form.watch("mode_key");

  useEffect(() => {
    if (!selectedModeKey && initialModeKey) {
      form.setValue("mode_key", initialModeKey);
    }
  }, [form, initialModeKey, selectedModeKey]);

  useEffect(() => {
    if (initialPrompt && !form.getValues("input_prompt")) {
      form.setValue("input_prompt", initialPrompt);
    }
  }, [form, initialPrompt]);

  useEffect(() => {
    if (selectedModeKey !== "auto" && proposal) {
      setProposal(null);
      setAutoModeState("idle");
      setFormError(null);
    }
  }, [proposal, selectedModeKey]);

  const selectedMode = useMemo(
    () => modesQuery.data?.find((mode) => mode.key === selectedModeKey),
    [modesQuery.data, selectedModeKey]
  );

  async function onSubmit(values: NewRunValues) {
    try {
      setFormError(null);
      if (values.mode_key === "auto") {
        setAutoModeState("creatingProposal");
        setStage("Generating workflow mode...");
        const nextProposal = await createProposal.mutateAsync({
          project_id: projectId,
          input_prompt: values.input_prompt
        });
        setProposal(nextProposal);
        setAutoModeState("reviewingProposal");
        setStage(null);
        return;
      }

      setStage("Creating run...");
      const run = await createRun.mutateAsync({
        project_id: projectId,
        mode_key: values.mode_key,
        input_prompt: values.input_prompt
      });
      const runId = getRunId(run);
      if (!runId) {
        throw new Error("Backend did not return a run id.");
      }

      setStage("Retrieving context and generating concepts...");
      await startRun.mutateAsync(runId);
      router.push(`/runs/${runId}`);
    } catch (error) {
      setStage(null);
      setAutoModeState("error");
      setFormError(selectedModeKey === "auto" ? getFriendlyAutoModeError(error) : error instanceof Error ? error.message : "Could not start run.");
    }
  }

  async function handleSaveProposal(config: GeneratedModeConfig) {
    if (!proposal) {
      return;
    }

    try {
      setFormError(null);
      setAutoModeState("savingEdits");
      const updated = await updateProposal.mutateAsync({ mode_config: config });
      setProposal(updated);
      setAutoModeState("reviewingProposal");
    } catch (error) {
      setAutoModeState("error");
      setFormError(getFriendlyAutoModeError(error));
    }
  }

  async function handleRegenerateProposal(feedback?: string) {
    if (!proposal) {
      return;
    }

    try {
      setFormError(null);
      setAutoModeState("regeneratingProposal");
      const regenerated = await regenerateProposal.mutateAsync({ feedback });
      setProposal(regenerated);
      setAutoModeState("reviewingProposal");
    } catch (error) {
      setAutoModeState("error");
      setFormError(getFriendlyAutoModeError(error));
    }
  }

  async function handleAcceptProposal(config: GeneratedModeConfig) {
    if (!proposal) {
      return;
    }

    try {
      setFormError(null);
      setAutoModeState("acceptingProposal");
      setStage("Accepting generated mode...");
      const accepted = await acceptProposal.mutateAsync({ mode_config: config });
      const runId = accepted.run.run_id;
      if (!runId) {
        throw new Error("Backend did not return a run id.");
      }

      setProposal(accepted.proposal);
      setAutoModeState("startingRun");
      setStage("Retrieving context and generating concepts...");
      await startRun.mutateAsync(runId);
      router.push(`/runs/${runId}`);
    } catch (error) {
      setStage(null);
      setAutoModeState("error");
      setFormError(getFriendlyAutoModeError(error));
    }
  }

  if (projectQuery.isLoading || modesQuery.isLoading) {
    return <LoadingState label="Preparing run form..." />;
  }

  if (projectQuery.isError) {
    return <ErrorState title="Could not load project" error={projectQuery.error} />;
  }

  if (modesQuery.isError) {
    return <ErrorState title="Could not load modes" error={modesQuery.error} />;
  }

  const isAutoMode = selectedModeKey === "auto";
  const submitting = createRun.isPending || startRun.isPending || createProposal.isPending;
  const proposalLocked = Boolean(proposal);

  return (
    <form className="grid min-w-0 gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(320px,380px)]" onSubmit={form.handleSubmit(onSubmit)}>
      <div className="space-y-5">
        <Card>
          <CardHeader>
            <CardTitle>1. Select Mode</CardTitle>
          </CardHeader>
          <CardContent>
            <ModeSelector
              selectedModeKey={selectedModeKey}
              onChange={(modeKey) => form.setValue("mode_key", modeKey, { shouldValidate: true })}
            />
            {form.formState.errors.mode_key && (
              <p className="mt-3 text-sm text-destructive">{form.formState.errors.mode_key.message}</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>2. Enter Prompt</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="input_prompt">Rough prompt</Label>
              <Textarea
                id="input_prompt"
                className="min-h-52"
                disabled={proposalLocked}
                placeholder="Describe the creative output you want and any constraints, audience, tone, examples, or source material to use."
                {...form.register("input_prompt")}
              />
              {form.formState.errors.input_prompt && (
                <p className="text-sm text-destructive">{form.formState.errors.input_prompt.message}</p>
              )}
            </div>

            {(formError || createRun.isError || startRun.isError) && (
              <p className="rounded-md border border-destructive/25 bg-destructive/10 p-3 text-sm text-destructive">
                {formError ?? (createRun.error ?? startRun.error)?.message}
              </p>
            )}

            {proposalLocked && (
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setProposal(null);
                  setAutoModeState("idle");
                  setFormError(null);
                }}
              >
                Edit prompt and regenerate mode
              </Button>
            )}

            {!proposalLocked && (
              <Button size="lg" type="submit" disabled={submitting}>
                {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
                {stage ?? (isAutoMode ? "Generate workflow mode" : "Generate Concepts")}
              </Button>
            )}
          </CardContent>
        </Card>

        {isAutoMode && proposal && (
          <ModeProposalReview
            proposal={proposal}
            saving={updateProposal.isPending || autoModeState === "savingEdits"}
            regenerating={regenerateProposal.isPending || autoModeState === "regeneratingProposal"}
            accepting={acceptProposal.isPending || autoModeState === "acceptingProposal"}
            starting={startRun.isPending || autoModeState === "startingRun"}
            error={formError}
            onSave={handleSaveProposal}
            onRegenerate={handleRegenerateProposal}
            onAccept={handleAcceptProposal}
          />
        )}
      </div>

      <aside className="min-w-0 space-y-4">
        <Card>
          <CardHeader>
            <CardTitle>{projectQuery.data?.name}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-muted-foreground">
            <p>{projectQuery.data?.goal || "No project goal set."}</p>
            <p className="rounded-md bg-muted p-3">
              Mode is user-controlled. Pick the workflow skill that should guide retrieval, concepts, questions, and evaluation.
            </p>
          </CardContent>
        </Card>

        {selectedMode && selectedModeKey !== "auto" ? (
          <ModeDetails mode={selectedMode} compact />
        ) : (
          isAutoMode && (
            <Card>
              <CardHeader>
                <CardTitle>Auto Mode Flow</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-muted-foreground">
                <p>Auto mode generates a run-specific workflow mode from your first prompt.</p>
                <p>Review the generated mode, edit the important fields, regenerate with feedback, then use it to start the run.</p>
              </CardContent>
            </Card>
          )
        )}
      </aside>
    </form>
  );
}
