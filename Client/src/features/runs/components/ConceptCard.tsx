import { Check, ShieldAlert } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils/cn";
import type { Concept } from "@/lib/types/api";

function metadataList(metadata: Record<string, unknown> | null | undefined, key: string) {
  const value = metadata?.[key];
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === "string") : [];
}

export function ConceptCard({
  concept,
  selected,
  onSelect,
  selecting
}: {
  concept: Concept;
  selected?: boolean;
  onSelect?: () => void;
  selecting?: boolean;
}) {
  const risks = metadataList(concept.metadata, "risks");
  const questions = metadataList(concept.metadata, "questions");

  return (
    <Card className={cn("h-full", selected && "border-primary bg-primary/5")}>
      <CardHeader>
        <div className="flex items-start justify-between gap-3">
          <CardTitle className="leading-snug">{concept.title}</CardTitle>
          {selected && (
            <Badge>
              <Check className="mr-1 h-3 w-3" />
              Selected
            </Badge>
          )}
        </div>
        {concept.angle && <p className="text-sm font-semibold text-primary">{concept.angle}</p>}
      </CardHeader>
      <CardContent className="space-y-4">
        {concept.summary && <p className="text-sm leading-6 text-muted-foreground">{concept.summary}</p>}
        {typeof concept.score === "number" && (
          <div className="rounded-md bg-muted p-3 text-sm font-bold">Concept score: {concept.score.toFixed(1)}</div>
        )}
        {risks.length > 0 && (
          <div>
            <p className="mb-2 flex items-center gap-2 text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              <ShieldAlert className="h-3.5 w-3.5" />
              Risks
            </p>
            <ul className="space-y-1 text-sm text-muted-foreground">
              {risks.map((risk) => (
                <li key={risk}>- {risk}</li>
              ))}
            </ul>
          </div>
        )}
        {questions.length > 0 && (
          <div className="rounded-md border bg-background/70 p-3">
            <p className="mb-2 text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Questions Preview
            </p>
            <ul className="space-y-1 text-sm text-muted-foreground">
              {questions.map((question) => (
                <li key={question}>- {question}</li>
              ))}
            </ul>
          </div>
        )}
        {onSelect && (
          <Button className="w-full" onClick={onSelect} disabled={selected || selecting}>
            Choose this direction
          </Button>
        )}
      </CardContent>
    </Card>
  );
}
