import { AlertTriangle } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { WorkflowRun } from "@/lib/types/api";

function getFailureDetails(run: WorkflowRun) {
  const errors = run.metadata?.errors;
  if (!errors) {
    return null;
  }

  if (typeof errors === "string") {
    return errors;
  }

  return JSON.stringify(errors, null, 2);
}

export function RunFailurePanel({ run }: { run: WorkflowRun }) {
  const details = getFailureDetails(run);

  return (
    <Card className="border-destructive/30 bg-destructive/5">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-destructive">
          <AlertTriangle className="h-4 w-4" />
          Workflow failed
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <p className="text-sm leading-6 text-muted-foreground">
          The backend stopped this LangGraph run before it could produce a final output. Check the details below and retry from the project if needed.
        </p>
        {details ? (
          <pre className="max-h-64 overflow-auto rounded-md border bg-background p-3 font-mono text-xs leading-5 text-muted-foreground">
            {details}
          </pre>
        ) : (
          <p className="rounded-md border border-dashed bg-background p-3 text-sm text-muted-foreground">
            No technical error details were included in run metadata.
          </p>
        )}
      </CardContent>
    </Card>
  );
}
