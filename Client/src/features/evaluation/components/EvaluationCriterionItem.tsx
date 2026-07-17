import { titleFromKey } from "@/lib/utils/text";

export function EvaluationCriterionItem({
  name,
  score,
  reason
}: {
  name: string;
  score: number;
  reason: string;
}) {
  return (
    <div className="rounded-md border bg-background/70 p-3">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm font-bold">{titleFromKey(name)}</p>
        <p className="text-sm font-bold text-primary">{score.toFixed(1)} / 5</p>
      </div>
      <p className="mt-1 text-sm leading-6 text-muted-foreground">{reason}</p>
    </div>
  );
}
