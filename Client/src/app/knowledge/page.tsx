import { PageHeader } from "@/components/layout/PageHeader";
import { KnowledgeIndexForm } from "@/features/knowledge/components/KnowledgeIndexForm";
import { KnowledgeSearchPanel } from "@/features/knowledge/components/KnowledgeSearchPanel";

export default function KnowledgePage() {
  return (
    <>
      <PageHeader
        title="Knowledge Base"
        description="Index reusable notes and inspect retrieval results before they influence workflow runs."
      />
      <div className="grid gap-5 xl:grid-cols-[420px_1fr]">
        <KnowledgeIndexForm />
        <KnowledgeSearchPanel />
      </div>
    </>
  );
}
