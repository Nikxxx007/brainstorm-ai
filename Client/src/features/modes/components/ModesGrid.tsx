"use client";

import { ErrorState } from "@/components/layout/ErrorState";
import { LoadingState } from "@/components/layout/LoadingState";
import { ModeCard } from "@/features/modes/components/ModeCard";
import { useModes } from "@/features/modes/hooks/useModes";

export function ModesGrid() {
  const modesQuery = useModes();

  if (modesQuery.isLoading) {
    return <LoadingState label="Loading modes..." />;
  }

  if (modesQuery.isError) {
    return <ErrorState title="Could not load modes" error={modesQuery.error} />;
  }

  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      {(modesQuery.data ?? []).map((mode) => (
        <ModeCard key={mode.key} mode={mode} href={`/modes/${mode.key}`} />
      ))}
    </div>
  );
}
