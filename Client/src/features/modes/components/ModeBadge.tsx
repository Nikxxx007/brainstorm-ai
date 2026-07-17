import { Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { titleFromKey } from "@/lib/utils/text";

export function ModeBadge({ modeKey }: { modeKey: string }) {
  return (
    <Badge variant="accent">
      <Sparkles className="mr-1 h-3 w-3" />
      {titleFromKey(modeKey)}
    </Badge>
  );
}
