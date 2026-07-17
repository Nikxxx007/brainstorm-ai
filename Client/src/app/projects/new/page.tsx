import { PageHeader } from "@/components/layout/PageHeader";
import { ProjectForm } from "@/features/projects/components/ProjectForm";

export default function NewProjectPage() {
  return (
    <>
      <PageHeader
        title="New Project"
        description="Create a project container for related prompts, context, concepts, evaluations, and outputs."
      />
      <ProjectForm />
    </>
  );
}
