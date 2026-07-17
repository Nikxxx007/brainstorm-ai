import { PageHeader } from "@/components/layout/PageHeader";
import { ModesGrid } from "@/features/modes/components/ModesGrid";

export default function ModesPage() {
  return (
    <>
      <PageHeader
        title="Modes"
        description="Browse workflow skills that control retrieval, concept generation, clarification, and evaluation rules."
      />
      <ModesGrid />
    </>
  );
}
