import { RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/layout/EmptyState";
import { ConceptCard } from "@/features/runs/components/ConceptCard";
import type { Concept } from "@/lib/types/api";

export function ConceptComparison({
  runId,
  concepts,
  selectedConceptId,
  onSelectConcept,
  onRegenerate,
  selecting
}: {
  runId: string;
  concepts: Concept[];
  selectedConceptId?: string;
  onSelectConcept: (conceptId: string) => Promise<void>;
  onRegenerate?: () => Promise<void>;
  selecting?: boolean;
}) {
  if (concepts.length === 0) {
    return (
      <EmptyState
        title="Concepts are not ready yet"
        description="The run will show comparable directions here after generation completes."
      />
    );
  }

  return (
    <section className="space-y-3" aria-labelledby={`concepts-${runId}`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id={`concepts-${runId}`} className="text-lg font-bold">
            Concept Comparison
          </h2>
          <p className="text-sm text-muted-foreground">Compare directions side by side before refining.</p>
        </div>
        {onRegenerate && (
          <Button variant="outline" onClick={() => void onRegenerate()}>
            <RotateCcw className="h-4 w-4" />
            Regenerate
          </Button>
        )}
      </div>
      <div className="grid gap-4 xl:grid-cols-3">
        {concepts.map((concept) => (
          <ConceptCard
            key={concept.id}
            concept={concept}
            selected={selectedConceptId === concept.id || concept.selected}
            selecting={selecting}
            onSelect={() => onSelectConcept(concept.id)}
          />
        ))}
      </div>
    </section>
  );
}
