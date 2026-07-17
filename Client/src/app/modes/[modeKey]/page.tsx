import { ModeDetailView } from "@/features/modes/components/ModeDetailView";

export default async function ModeDetailPage({
  params
}: {
  params: Promise<{ modeKey: string }>;
}) {
  const { modeKey } = await params;
  return <ModeDetailView modeKey={modeKey} />;
}
