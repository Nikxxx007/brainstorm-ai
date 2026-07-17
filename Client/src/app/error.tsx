"use client";

import { ErrorState } from "@/components/layout/ErrorState";

export default function AppError({ error }: { error: Error }) {
  return <ErrorState title="The workspace route failed" error={error} />;
}
