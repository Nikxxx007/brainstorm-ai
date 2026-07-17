import { AlertTriangle } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";

export function ErrorState({ title = "Something failed", error }: { title?: string; error?: unknown }) {
  const message = error instanceof Error ? error.message : "Check that the local backend is running.";

  return (
    <Card className="border-destructive/30">
      <CardContent className="flex gap-3 p-5">
        <div className="grid h-9 w-9 shrink-0 place-items-center rounded-md bg-destructive/10 text-destructive">
          <AlertTriangle className="h-4 w-4" />
        </div>
        <div>
          <h2 className="font-bold">{title}</h2>
          <p className="mt-1 text-sm leading-6 text-muted-foreground">{message}</p>
        </div>
      </CardContent>
    </Card>
  );
}
