import { Gauge } from "lucide-react";

export function EvaluationScore({ score }: { score?: number | null }) {
  return (
    <div className="rounded-md bg-primary/10 p-4 text-primary">
      <div className="flex items-center gap-2 text-sm font-bold">
        <Gauge className="h-4 w-4" />
        Quality Score
      </div>
      <p className="mt-2 font-display text-4xl font-bold">
        {typeof score === "number" ? `${score.toFixed(1)} / 5` : "Pending"}
      </p>
    </div>
  );
}
