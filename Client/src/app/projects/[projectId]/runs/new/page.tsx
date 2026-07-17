import { PageHeader } from "@/components/layout/PageHeader";
import { NewRunForm } from "@/features/runs/components/NewRunForm";

export default async function NewRunPage({
  params,
  searchParams
}: {
  params: Promise<{ projectId: string }>;
  searchParams: Promise<{ mode?: string | string[]; prompt?: string | string[] }>;
}) {
  const [{ projectId }, query] = await Promise.all([params, searchParams]);
  const initialModeKey = typeof query.mode === "string" ? query.mode : undefined;
  const initialPrompt = typeof query.prompt === "string" ? query.prompt : undefined;

  return (
    <>
      <PageHeader
        title="New Run"
        description="Choose a workflow mode, enter a rough prompt, and generate comparable concepts."
      />
      <NewRunForm projectId={projectId} initialModeKey={initialModeKey} initialPrompt={initialPrompt} />
    </>
  );
}
