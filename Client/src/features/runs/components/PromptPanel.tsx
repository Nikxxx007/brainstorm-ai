"use client";

import { Loader2, PencilLine, Save, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { ExtractedIntentPanel } from "@/features/runs/components/ExtractedIntentPanel";

export function PromptPanel({
  prompt,
  extractedIntent,
  canEditPrompt,
  onSavePromptEdit,
  savingPrompt,
  promptEditError
}: {
  prompt: string;
  extractedIntent?: Record<string, unknown> | null;
  canEditPrompt?: boolean;
  onSavePromptEdit?: (prompt: string) => Promise<void>;
  savingPrompt?: boolean;
  promptEditError?: string | null;
}) {
  const [editing, setEditing] = useState(false);
  const [draftPrompt, setDraftPrompt] = useState(prompt);
  const promptChanged = draftPrompt.trim() !== prompt.trim();
  const canSavePrompt = draftPrompt.trim().length >= 10 && promptChanged && !savingPrompt;

  useEffect(() => {
    setDraftPrompt(prompt);
    setEditing(false);
  }, [prompt]);

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <CardTitle>Original Prompt</CardTitle>
          {canEditPrompt && onSavePromptEdit && !editing && (
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setDraftPrompt(prompt);
                setEditing(true);
              }}
            >
              <PencilLine className="h-4 w-4" />
              Edit prompt
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {editing ? (
          <div className="space-y-3 rounded-md border bg-background/70 p-4">
            <div className="space-y-2">
              <Label htmlFor="revised-prompt">Revised prompt</Label>
              <Textarea
                id="revised-prompt"
                className="min-h-40"
                value={draftPrompt}
                onChange={(event) => setDraftPrompt(event.target.value)}
              />
            </div>
            <p className="rounded-md border border-accent/30 bg-accent/10 p-3 text-sm leading-6 text-accent">
              Changing the prompt will clear generated concepts, questions, answers, retrieved context, and evaluations for this run. The run will return to draft state and can be started again.
            </p>
            {promptEditError && (
              <p className="rounded-md border border-destructive/25 bg-destructive/10 p-3 text-sm text-destructive">
                {promptEditError}
              </p>
            )}
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                disabled={!canSavePrompt}
                onClick={() => void onSavePromptEdit?.(draftPrompt.trim())}
              >
                {savingPrompt ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
                Save prompt edit
              </Button>
              <Button type="button" variant="outline" disabled={savingPrompt} onClick={() => setEditing(false)}>
                <X className="h-4 w-4" />
                Cancel
              </Button>
            </div>
          </div>
        ) : (
          <p className="whitespace-pre-wrap text-sm leading-7">{prompt}</p>
        )}
        {extractedIntent && Object.keys(extractedIntent).length > 0 && (
          <ExtractedIntentPanel extractedIntent={extractedIntent} />
        )}
      </CardContent>
    </Card>
  );
}
