import { Inbox } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";

export function EmptyState({
  title,
  description,
  action
}: {
  title: string;
  description?: string;
  action?: React.ReactNode;
}) {
  return (
    <Card className="border-dashed">
      <CardContent className="flex flex-col items-center justify-center px-6 py-14 text-center">
        <div className="mb-4 grid h-11 w-11 place-items-center rounded-md bg-muted text-muted-foreground">
          <Inbox className="h-5 w-5" />
        </div>
        <h2 className="text-lg font-bold">{title}</h2>
        {description && <p className="mt-2 max-w-lg text-sm leading-6 text-muted-foreground">{description}</p>}
        {action && <div className="mt-5">{action}</div>}
      </CardContent>
    </Card>
  );
}
