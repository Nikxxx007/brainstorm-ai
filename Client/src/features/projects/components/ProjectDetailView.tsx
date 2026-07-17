"use client";

import Link from "next/link";
import { Archive, ArrowLeft, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/layout/ErrorState";
import { LoadingState } from "@/components/layout/LoadingState";
import { PageHeader } from "@/components/layout/PageHeader";
import { ProjectOverview } from "@/features/projects/components/ProjectOverview";
import { useArchiveProject, useProject, useProjectRuns } from "@/features/projects/hooks/useProjects";
import { useModes } from "@/features/modes/hooks/useModes";

export function ProjectDetailView({ projectId }: { projectId: string }) {
  const projectQuery = useProject(projectId);
  const runsQuery = useProjectRuns(projectId);
  const modesQuery = useModes();
  const archiveProject = useArchiveProject(projectId);

  if (projectQuery.isLoading || runsQuery.isLoading || modesQuery.isLoading) {
    return <LoadingState label="Loading project workspace..." />;
  }

  if (projectQuery.isError || !projectQuery.data) {
    return <ErrorState title="Could not load project" error={projectQuery.error} />;
  }

  if (runsQuery.isError) {
    return <ErrorState title="Could not load project runs" error={runsQuery.error} />;
  }

  if (modesQuery.isError) {
    return <ErrorState title="Could not load modes" error={modesQuery.error} />;
  }

  const project = projectQuery.data;

  return (
    <>
      <PageHeader
        title={project.name}
        description={project.description ?? "Project workspace overview."}
        actions={
          <>
            <Button asChild variant="outline">
              <Link href="/projects">
                <ArrowLeft className="h-4 w-4" />
                Back to Projects
              </Link>
            </Button>
            <Button asChild>
              <Link href={`/projects/${project.id}/runs/new`}>
                <Plus className="h-4 w-4" />
                New Run
              </Link>
            </Button>
            <Button
              variant="outline"
              disabled={archiveProject.isPending || project.status === "archived"}
              onClick={() => archiveProject.mutate()}
            >
              <Archive className="h-4 w-4" />
              Archive
            </Button>
          </>
        }
      />
      <ProjectOverview project={project} runs={runsQuery.data ?? []} modes={modesQuery.data ?? []} />
    </>
  );
}
