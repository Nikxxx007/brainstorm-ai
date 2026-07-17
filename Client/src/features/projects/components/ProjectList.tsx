"use client";

import Link from "next/link";
import { Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/layout/EmptyState";
import { ErrorState } from "@/components/layout/ErrorState";
import { LoadingState } from "@/components/layout/LoadingState";
import { ProjectCard } from "@/features/projects/components/ProjectCard";
import { useProjects } from "@/features/projects/hooks/useProjects";

export function ProjectList() {
  const projectsQuery = useProjects();

  if (projectsQuery.isLoading) {
    return <LoadingState label="Loading projects..." />;
  }

  if (projectsQuery.isError) {
    return <ErrorState title="Could not load projects" error={projectsQuery.error} />;
  }

  const projects = projectsQuery.data ?? [];

  if (projects.length === 0) {
    return (
      <EmptyState
        title="No projects yet"
        description="Create the first creative workspace before starting workflow runs."
        action={
          <Button asChild>
            <Link href="/projects/new">
              <Plus className="h-4 w-4" />
              New Project
            </Link>
          </Button>
        }
      />
    );
  }

  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      {projects.map((project) => (
        <ProjectCard key={project.id} project={project} />
      ))}
    </div>
  );
}
