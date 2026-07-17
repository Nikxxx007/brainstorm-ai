import { Loader2 } from "lucide-react";

export function LoadingState({ label = "Loading workspace data..." }: { label?: string }) {
  return (
    <div className="flex min-h-[220px] items-center justify-center rounded-lg border bg-surface">
      <div className="flex items-center gap-3 text-sm font-semibold text-muted-foreground">
        <Loader2 className="h-4 w-4 animate-spin" />
        {label}
      </div>
    </div>
  );
}
