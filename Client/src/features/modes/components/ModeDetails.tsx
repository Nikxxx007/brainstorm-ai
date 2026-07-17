import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { titleFromKey } from "@/lib/utils/text";
import type { Mode } from "@/lib/types/api";
import { cn } from "@/lib/utils/cn";

function listValue(values?: string[]) {
  if (!values || values.length === 0) {
    return <p className="text-sm text-muted-foreground">None configured.</p>;
  }

  return (
    <div className="flex flex-wrap gap-2">
      {values.map((value) => (
        <Badge key={value} variant="secondary">
          {value}
        </Badge>
      ))}
    </div>
  );
}

export function ModeDetails({ mode, compact = false }: { mode: Mode; compact?: boolean }) {
  const sectionClassName = "min-w-0 space-y-2";

  return (
    <div className={cn("grid min-w-0 gap-5", !compact && "xl:grid-cols-[minmax(0,1fr)_380px]")}>
      <Card className="min-w-0">
        <CardHeader>
          <CardTitle className="break-words leading-tight">{mode.name}</CardTitle>
          {mode.description && (
            <p className="break-words text-sm leading-6 text-muted-foreground">{mode.description}</p>
          )}
        </CardHeader>
        <CardContent className={cn("min-w-0 gap-5", compact ? "grid grid-cols-1" : "grid md:grid-cols-2")}>
          <section className={sectionClassName}>
            <h2 className="font-bold">Required Inputs</h2>
            {listValue(mode.required_inputs)}
          </section>
          <section className={sectionClassName}>
            <h2 className="font-bold">Output Format</h2>
            {listValue(mode.generation?.output_format)}
          </section>
          <section className={sectionClassName}>
            <h2 className="font-bold">Retrieval Folders</h2>
            {listValue(mode.retrieval?.folders)}
          </section>
          <section className={sectionClassName}>
            <h2 className="font-bold">Retrieval Tags</h2>
            {listValue(mode.retrieval?.tags)}
          </section>
          <section className={sectionClassName}>
            <h2 className="font-bold">Clarification Focus</h2>
            {listValue(mode.clarification?.question_focus)}
          </section>
          <section className={sectionClassName}>
            <h2 className="font-bold">Generation Rules</h2>
            <p className="break-words text-sm leading-6 text-muted-foreground">
              Concepts: {mode.generation?.concepts_count ?? "default"} · Max chunks:{" "}
              {mode.retrieval?.max_chunks ?? "default"} · Max questions:{" "}
              {mode.clarification?.max_questions ?? "default"}
            </p>
          </section>
        </CardContent>
      </Card>

      <Card className="min-w-0">
        <CardHeader>
          <CardTitle>Quality Criteria</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {mode.quality_criteria && mode.quality_criteria.length > 0 ? (
            mode.quality_criteria.map((criterion) => (
              <div key={criterion.key} className="min-w-0 rounded-md border bg-background/70 p-3">
                <p className="break-words text-sm font-bold">{titleFromKey(criterion.key)}</p>
                <p className="mt-1 break-words text-sm leading-6 text-muted-foreground">{criterion.description}</p>
              </div>
            ))
          ) : (
            <p className="text-sm text-muted-foreground">No quality criteria configured.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
