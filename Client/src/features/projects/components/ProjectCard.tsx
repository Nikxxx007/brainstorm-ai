import Link from "next/link";
import { ArrowRight, CalendarDays, Target } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatRelativeTime } from "@/lib/utils/dates";
import { truncateText } from "@/lib/utils/text";
import type { Project } from "@/lib/types/api";

export function ProjectCard({ project }: { project: Project }) {
  return (
    <Link href={`/projects/${project.id}`} className="group block">
      <Card className="h-full transition-transform group-hover:-translate-y-0.5 group-hover:border-primary/30">
        <CardHeader>
          <div className="flex items-start justify-between gap-3">
            <CardTitle className="leading-snug">{project.name}</CardTitle>
            <Badge variant={project.status === "active" ? "default" : "secondary"}>{project.status}</Badge>
          </div>
          {project.description && (
            <p className="text-sm leading-6 text-muted-foreground">{truncateText(project.description, 150)}</p>
          )}
        </CardHeader>
        <CardContent className="space-y-4">
          {project.goal && (
            <div className="flex gap-2 rounded-md bg-muted/60 p-3 text-sm">
              <Target className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
              <span>{truncateText(project.goal, 130)}</span>
            </div>
          )}
          <div className="flex items-center justify-between border-t pt-4 text-xs text-muted-foreground">
            <span className="flex items-center gap-1.5">
              <CalendarDays className="h-3.5 w-3.5" />
              {formatRelativeTime(project.created_at)}
            </span>
            <span className="flex items-center gap-1 font-semibold text-primary">
              Open
              <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
            </span>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}
