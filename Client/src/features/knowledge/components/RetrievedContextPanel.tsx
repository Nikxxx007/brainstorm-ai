import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { RetrievedChunkCard } from "@/features/knowledge/components/RetrievedChunkCard";
import type { RetrievedContext } from "@/lib/types/api";

export function RetrievedContextPanel({ context }: { context?: RetrievedContext | null }) {
  const chunks = context?.chunks ?? [];

  return (
    <Card>
      <CardHeader>
        <CardTitle>Retrieved Context</CardTitle>
        <p className="text-sm text-muted-foreground">Knowledge that influenced this run.</p>
      </CardHeader>
      <CardContent className="space-y-3">
        {context?.summary && (
          <div className="rounded-md bg-muted p-3 text-sm leading-6 text-muted-foreground">{context.summary}</div>
        )}
        {chunks.length > 0 ? (
          chunks.map((chunk) => <RetrievedChunkCard key={chunk.chunk_id} chunk={chunk} />)
        ) : (
          <p className="rounded-md border border-dashed p-3 text-sm text-muted-foreground">
            No retrieved chunks available yet.
          </p>
        )}
      </CardContent>
    </Card>
  );
}
