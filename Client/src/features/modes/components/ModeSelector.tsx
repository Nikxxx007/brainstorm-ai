"use client";

import { ErrorState } from "@/components/layout/ErrorState";
import { LoadingState } from "@/components/layout/LoadingState";
import { ModeCard } from "@/features/modes/components/ModeCard";
import { useModes } from "@/features/modes/hooks/useModes";

export function ModeSelector({
  selectedModeKey,
  onChange
}: {
  selectedModeKey?: string;
  onChange: (modeKey: string) => void;
}) {
  const modesQuery = useModes();

  if (modesQuery.isLoading) {
    return <LoadingState label="Loading modes..." />;
  }

  if (modesQuery.isError) {
    return <ErrorState title="Could not load modes" error={modesQuery.error} />;
  }

  const modes = modesQuery.data ?? [];

  return (
    <div className="grid gap-3 lg:grid-cols-3">
      {modes.map((mode) => (
        <ModeCard
          key={mode.key}
          mode={mode}
          selected={selectedModeKey === mode.key}
          onSelect={() => onChange(mode.key)}
        />
      ))}
    </div>
  );
}
