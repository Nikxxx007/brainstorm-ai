import Link from "next/link";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/layout/EmptyState";

export default function NotFound() {
  return (
    <EmptyState
      title="Route not found"
      description="That workspace view does not exist."
      action={
        <Button asChild>
          <Link href="/projects">Back to Projects</Link>
        </Button>
      }
    />
  );
}
