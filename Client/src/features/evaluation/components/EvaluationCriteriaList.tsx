import { titleFromKey } from "@/lib/utils/text";
import type { Evaluation } from "@/lib/types/api";

export function EvaluationCriteriaList({ criteria }: { criteria: Evaluation["criteria"] }) {
  return (
    <div className="space-y-2">
      {Object.entries(criteria).map(([key, value]) => (
        <div key={key} className="rounded-md border bg-background/70 p-3">
          <div className="flex items-center justify-between gap-3">
            <p className="text-sm font-bold">{titleFromKey(key)}</p>
            <p className="text-sm font-bold text-primary">{value.score.toFixed(1)} / 5</p>
          </div>
          <p className="mt-1 text-sm leading-6 text-muted-foreground">{value.reason}</p>
        </div>
      ))}
    </div>
  );
}
