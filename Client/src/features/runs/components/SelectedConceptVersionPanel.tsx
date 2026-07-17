import { GitCommitVertical } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Concept, ConceptVersion } from "@/lib/types/api";
import { formatDateTime } from "@/lib/utils/dates";

function latestVersion(versions?: ConceptVersion[]) {
  if (!versions || versions.length === 0) {
    return null;
  }

  return [...versions].sort((a, b) => b.version_number - a.version_number)[0];
}

export function SelectedConceptVersionPanel({ concept }: { concept?: Concept | null }) {
  const version = latestVersion(concept?.versions);

  if (!concept || !version) {
    return null;
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <GitCommitVertical className="h-4 w-4 text-primary" />
          Latest Selected Concept Version
        </CardTitle>
        <p className="text-sm text-muted-foreground">
          {concept.title} · Version {version.version_number} · {formatDateTime(version.created_at)}
        </p>
      </CardHeader>
      <CardContent className="space-y-4">
        {version.change_reason && (
          <div className="rounded-md bg-muted p-3 text-sm leading-6 text-muted-foreground">
            {version.change_reason}
          </div>
        )}
        <div className="rounded-md border bg-background/70 p-4">
          <pre className="whitespace-pre-wrap font-sans text-sm leading-7">{version.content}</pre>
        </div>
      </CardContent>
    </Card>
  );
}
