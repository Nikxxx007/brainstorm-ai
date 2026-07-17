import { RotateCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EvaluationCriteriaList } from "@/features/evaluation/components/EvaluationCriteriaList";
import { EvaluationScore } from "@/features/evaluation/components/EvaluationScore";
import type { Evaluation } from "@/lib/types/api";

export function EvaluationPanel({
  evaluation,
  onReevaluate,
  evaluating
}: {
  evaluation?: Evaluation | null;
  onReevaluate?: () => Promise<void>;
  evaluating?: boolean;
}) {
  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <CardTitle>Evaluation</CardTitle>
          {onReevaluate && (
            <Button size="sm" variant="outline" onClick={() => void onReevaluate()} disabled={evaluating}>
              <RotateCw className="h-4 w-4" />
              Re-evaluate
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <EvaluationScore score={evaluation?.total_score} />
        {evaluation ? (
          <>
            <EvaluationCriteriaList criteria={evaluation.criteria} />
            {evaluation.critique && (
              <div className="rounded-md border bg-background/70 p-3">
                <p className="text-sm font-bold">Critique</p>
                <p className="mt-1 text-sm leading-6 text-muted-foreground">{evaluation.critique}</p>
              </div>
            )}
            {evaluation.suggestions && (
              <div className="rounded-md border bg-background/70 p-3">
                <p className="text-sm font-bold">Suggestions</p>
                <p className="mt-1 text-sm leading-6 text-muted-foreground">{evaluation.suggestions}</p>
              </div>
            )}
          </>
        ) : (
          <p className="rounded-md border border-dashed p-3 text-sm text-muted-foreground">
            Evaluation appears after refinement or finalization. The panel will show score, criteria, critique, and suggestions.
          </p>
        )}
      </CardContent>
    </Card>
  );
}
