import { FileText } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { RetrievedContext } from "@/lib/types/api";

export function KnowledgeSourceList({ context }: { context?: RetrievedContext | null }) {
  const sources = context?.sources ?? [];

  if (sources.length === 0) {
    return null;
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Sources</CardTitle>
      </CardHeader>
      <CardContent className="space-y-2">
        {sources.map((source) => (
          <div key={source.source_path} className="flex gap-2 rounded-md border bg-background/70 p-3 text-sm">
            <FileText className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
            <div className="min-w-0">
              <p className="font-semibold">{source.title || "Source"}</p>
              <p className="truncate font-mono text-xs text-muted-foreground">{source.source_path}</p>
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
