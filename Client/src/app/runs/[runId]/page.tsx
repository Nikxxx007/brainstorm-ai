import { RunWorkspace } from "@/features/runs/components/RunWorkspace";

export default async function RunDetailPage({
  params
}: {
  params: Promise<{ runId: string }>;
}) {
  const { runId } = await params;
  return <RunWorkspace runId={runId} />;
}
