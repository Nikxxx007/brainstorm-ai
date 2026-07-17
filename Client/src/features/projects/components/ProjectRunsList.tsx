import Link from "next/link";
import { ArrowRight, Clock3 } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { RunStatusBadge } from "@/features/runs/components/RunStatusBadge";
import { formatRelativeTime } from "@/lib/utils/dates";
import { truncateText, titleFromKey } from "@/lib/utils/text";
import type { WorkflowRun } from "@/lib/types/api";

export function ProjectRunsList({ runs }: { runs: WorkflowRun[] }) {
  if (runs.length === 0) {
    return (
      <Card className="border-dashed">
        <CardContent className="p-5 text-sm text-muted-foreground">
          No runs yet. Start one to generate concepts, retrieve context, and save output.
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-2">
      {runs.map((run) => (
        <Link
          key={run.id}
          href={`/runs/${run.id}`}
          className="grid gap-3 rounded-lg border bg-surface p-4 transition-colors hover:border-primary/35 md:grid-cols-[1fr_auto]"
        >
          <div className="min-w-0">
            <div className="mb-2 flex flex-wrap items-center gap-2">
              <RunStatusBadge status={run.status} />
              <span className="text-xs font-semibold text-muted-foreground">{titleFromKey(run.mode_key)}</span>
            </div>
            <p className="font-semibold">{truncateText(run.input_prompt, 150)}</p>
            <p className="mt-2 flex items-center gap-1.5 text-xs text-muted-foreground">
              <Clock3 className="h-3.5 w-3.5" />
              {formatRelativeTime(run.created_at)}
            </p>
          </div>
          <span className="flex items-center gap-1 self-center text-sm font-semibold text-primary">
            Open <ArrowRight className="h-4 w-4" />
          </span>
        </Link>
      ))}
    </div>
  );
}
