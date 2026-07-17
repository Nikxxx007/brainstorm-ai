import { Badge } from "@/components/ui/badge";
import type { RunStatus } from "@/lib/types/api";
import { titleFromKey } from "@/lib/utils/text";

const statusVariant: Record<RunStatus, "default" | "secondary" | "accent" | "destructive" | "outline"> = {
  created: "secondary",
  analyzing_input: "accent",
  retrieving_context: "accent",
  concepts_generated: "default",
  waiting_for_user_answers: "accent",
  refining: "accent",
  evaluating: "accent",
  needs_improvement: "outline",
  finalized: "default",
  failed: "destructive"
};

export function RunStatusBadge({ status }: { status: RunStatus }) {
  return <Badge variant={statusVariant[status]}>{titleFromKey(status)}</Badge>;
}
