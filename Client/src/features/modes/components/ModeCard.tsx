import Link from "next/link";
import { CheckCircle2, FolderSearch, ListChecks } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils/cn";
import type { Mode } from "@/lib/types/api";

export function ModeCard({
  mode,
  selected,
  onSelect,
  href,
  compact = false
}: {
  mode: Mode;
  selected?: boolean;
  onSelect?: () => void;
  href?: string;
  compact?: boolean;
}) {
  const criteriaCount = mode.quality_criteria?.length ?? 0;
  const foldersCount = mode.retrieval?.folders?.length ?? 0;
  const showSummaryBadges = criteriaCount > 0 || foldersCount > 0;

  const body = (
    <Card
      className={cn(
        "h-full transition-colors",
        selected && "border-primary bg-primary/5",
        (href || onSelect) && "hover:border-primary/35"
      )}
    >
      <CardHeader className={compact ? "p-4" : undefined}>
        <div className="flex items-start justify-between gap-3">
          <CardTitle className="leading-snug">{mode.name}</CardTitle>
          {selected && (
            <Badge>
              <CheckCircle2 className="mr-1 h-3 w-3" />
              Selected
            </Badge>
          )}
        </div>
        {mode.description && <p className="text-sm leading-6 text-muted-foreground">{mode.description}</p>}
      </CardHeader>
      <CardContent className={cn("space-y-3", compact && "p-4 pt-0")}>
        {showSummaryBadges && (
          <div className="flex flex-wrap gap-2">
            {criteriaCount > 0 && (
              <Badge variant="secondary">
                <ListChecks className="mr-1 h-3 w-3" />
                {criteriaCount} criteria
              </Badge>
            )}
            {foldersCount > 0 && (
              <Badge variant="secondary">
                <FolderSearch className="mr-1 h-3 w-3" />
                {foldersCount} folders
              </Badge>
            )}
          </div>
        )}
        {!compact && mode.required_inputs && mode.required_inputs.length > 0 && (
          <div>
            <p className="mb-2 text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Required Inputs
            </p>
            <div className="flex flex-wrap gap-2">
              {mode.required_inputs.map((input) => (
                <Badge key={input} variant="outline">
                  {input}
                </Badge>
              ))}
            </div>
          </div>
        )}
        {onSelect && (
          <Button className="w-full" type="button" variant={selected ? "default" : "outline"} onClick={onSelect}>
            Choose Mode
          </Button>
        )}
      </CardContent>
    </Card>
  );

  if (href) {
    return (
      <Link href={href} className="block">
        {body}
      </Link>
    );
  }

  return body;
}
