import { CheckCircle2, Circle, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils/cn";
import type { RunStatus } from "@/lib/types/api";

const steps = [
  { key: "created", label: "Prompt" },
  { key: "analyzing_input", label: "Analyze" },
  { key: "retrieving_context", label: "Retrieval" },
  { key: "concepts_generated", label: "Concepts" },
  { key: "waiting_for_user_answers", label: "Questions" },
  { key: "refining", label: "Refinement" },
  { key: "evaluating", label: "Evaluation" },
  { key: "finalized", label: "Final" }
] satisfies Array<{ key: RunStatus; label: string }>;

const statusIndex: Record<RunStatus, number> = {
  created: 0,
  analyzing_input: 1,
  retrieving_context: 2,
  concepts_generated: 3,
  waiting_for_user_answers: 4,
  refining: 5,
  evaluating: 6,
  needs_improvement: 6,
  finalized: 7,
  failed: -1
};

export function WorkflowStepper({ status }: { status: RunStatus }) {
  const activeIndex = statusIndex[status];
  const failed = status === "failed";
  const finalized = status === "finalized";

  return (
    <div className="rounded-lg border bg-surface p-4">
      <div className="grid gap-2 md:grid-cols-4 xl:grid-cols-8">
        {steps.map((step, index) => {
          const complete = !failed && (activeIndex > index || finalized);
          const active = !failed && !finalized && activeIndex === index;
          return (
            <div
              key={step.key}
              className={cn(
                "flex items-center gap-2 rounded-md border px-3 py-2 text-xs font-bold",
                complete && "border-primary/25 bg-primary/10 text-primary",
                active && "border-accent/30 bg-accent/10 text-accent",
                !complete && !active && "bg-background text-muted-foreground",
                failed && "bg-destructive/10 text-destructive"
              )}
            >
              {complete ? (
                <CheckCircle2 className="h-3.5 w-3.5" />
              ) : active ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Circle className="h-3.5 w-3.5" />
              )}
              {step.label}
            </div>
          );
        })}
      </div>
    </div>
  );
}
