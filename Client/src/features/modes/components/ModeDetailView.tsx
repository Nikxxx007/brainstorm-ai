"use client";

import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/layout/ErrorState";
import { LoadingState } from "@/components/layout/LoadingState";
import { PageHeader } from "@/components/layout/PageHeader";
import { ModeDetails } from "@/features/modes/components/ModeDetails";
import { useMode } from "@/features/modes/hooks/useModes";
import { titleFromKey } from "@/lib/utils/text";

export function ModeDetailView({ modeKey }: { modeKey: string }) {
  const modeQuery = useMode(modeKey);

  if (modeQuery.isLoading) {
    return <LoadingState label="Loading mode details..." />;
  }

  if (modeQuery.isError || !modeQuery.data) {
    return <ErrorState title="Could not load mode" error={modeQuery.error} />;
  }

  return (
    <>
      <PageHeader
        title={modeQuery.data.name}
        description={`Read-only workflow rules for ${titleFromKey(modeKey)}.`}
        actions={
          <Button asChild variant="outline">
            <Link href="/modes">
              <ArrowLeft className="h-4 w-4" />
              Back to Modes
            </Link>
          </Button>
        }
      />
      <ModeDetails mode={modeQuery.data} />
    </>
  );
}
