import Link from "next/link";
import { Plus, Target } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ModeCard } from "@/features/modes/components/ModeCard";
import { ProjectRunsList } from "@/features/projects/components/ProjectRunsList";
import { formatDateTime } from "@/lib/utils/dates";
import type { Mode, Project, WorkflowRun } from "@/lib/types/api";

export function ProjectOverview({
  project,
  runs,
  modes
}: {
  project: Project;
  runs: WorkflowRun[];
  modes: Mode[];
}) {
  return (
    <div className="grid gap-5 xl:grid-cols-[1fr_360px]">
      <div className="space-y-5">
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <CardTitle>Project Goal</CardTitle>
              <Badge variant={project.status === "active" ? "default" : "secondary"}>{project.status}</Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-md bg-muted/65 p-4">
              <div className="mb-2 flex items-center gap-2 text-sm font-bold">
                <Target className="h-4 w-4 text-primary" />
                Target outcome
              </div>
              <p className="text-sm leading-6 text-muted-foreground">
                {project.goal || "No goal has been added for this project yet."}
              </p>
            </div>
            {project.description && <p className="text-sm leading-6">{project.description}</p>}
            <p className="text-xs text-muted-foreground">Created {formatDateTime(project.created_at)}</p>
          </CardContent>
        </Card>

        <section>
          <div className="mb-3 flex items-center justify-between gap-3">
            <h2 className="text-lg font-bold">Recent Runs</h2>
            <Button asChild size="sm">
              <Link href={`/projects/${project.id}/runs/new`}>
                <Plus className="h-4 w-4" />
                New Run
              </Link>
            </Button>
          </div>
          <ProjectRunsList runs={runs} />
        </section>
      </div>

      <aside className="space-y-3">
        <div>
          <h2 className="text-lg font-bold">Suggested Modes</h2>
          <p className="mt-1 text-sm text-muted-foreground">Pick a workflow skill when starting the next run.</p>
        </div>
        <div className="space-y-3">
          {modes.slice(0, 3).map((mode) => (
            <ModeCard key={mode.key} mode={mode} href={`/projects/${project.id}/runs/new?mode=${mode.key}`} compact />
          ))}
        </div>
      </aside>
    </div>
  );
}
