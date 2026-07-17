import Link from "next/link";
import { Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/layout/PageHeader";
import { ProjectList } from "@/features/projects/components/ProjectList";

export default function ProjectsPage() {
  return (
    <>
      <PageHeader
        title="Projects"
        description="Manage creative workspaces and start repeatable AI workflow runs."
        actions={
          <Button asChild>
            <Link href="/projects/new">
              <Plus className="h-4 w-4" />
              New Project
            </Link>
          </Button>
        }
      />
      <ProjectList />
    </>
  );
}
