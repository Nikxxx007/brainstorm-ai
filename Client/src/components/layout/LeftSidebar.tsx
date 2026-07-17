"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BookOpenText, FolderKanban, Gauge, Settings, Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils/cn";
import { truncateText } from "@/lib/utils/text";
import { useProjects } from "@/features/projects/hooks/useProjects";

const navItems = [
  { href: "/projects", label: "Projects", icon: FolderKanban },
  { href: "/knowledge", label: "Knowledge Base", icon: BookOpenText },
  { href: "/modes", label: "Modes", icon: Sparkles },
  { href: "/settings", label: "Settings", icon: Settings }
];

export function LeftSidebar({ collapsed }: { collapsed: boolean }) {
  const pathname = usePathname();
  const projectsQuery = useProjects();
  const projects = projectsQuery.data?.slice(0, 5) ?? [];

  return (
    <aside
      className={cn(
        "fixed inset-y-0 left-0 z-30 border-r bg-surface/95 backdrop-blur transition-[width] duration-200",
        collapsed ? "w-[76px]" : "w-[280px]"
      )}
    >
      <div className="flex h-full flex-col">
        <Link href="/projects" className="flex h-16 items-center gap-3 border-b px-5">
          <div className="grid h-9 w-9 shrink-0 place-items-center rounded-md bg-primary text-primary-foreground">
            <Gauge className="h-4 w-4" />
          </div>
          {!collapsed && (
            <div className="min-w-0">
              <div className="font-display text-lg font-bold leading-none">Workbench</div>
              <div className="mt-1 text-xs text-muted-foreground">Creative process OS</div>
            </div>
          )}
        </Link>

        <nav className="space-y-1 p-3">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex h-10 items-center gap-3 rounded-md px-3 text-sm font-semibold transition-colors",
                  active ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted hover:text-foreground",
                  collapsed && "justify-center px-0"
                )}
                title={collapsed ? item.label : undefined}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {!collapsed && <span>{item.label}</span>}
              </Link>
            );
          })}
        </nav>

        {!collapsed && (
          <div className="mt-2 border-t px-4 py-5">
            <div className="mb-3 flex items-center justify-between">
              <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">Recent Projects</p>
              <Badge variant="secondary">{projects.length}</Badge>
            </div>
            <div className="space-y-1.5">
              {projects.length > 0 ? (
                projects.map((project) => (
                  <Link
                    key={project.id}
                    href={`/projects/${project.id}`}
                    className="block rounded-md border bg-background/70 px-3 py-2 text-sm hover:bg-muted/70"
                  >
                    <span className="block font-semibold">{truncateText(project.name, 26)}</span>
                    <span className="mt-1 block text-xs text-muted-foreground">{project.status}</span>
                  </Link>
                ))
              ) : (
                <p className="rounded-md border border-dashed p-3 text-sm text-muted-foreground">
                  Projects will appear here after the backend responds.
                </p>
              )}
            </div>
          </div>
        )}
      </div>
    </aside>
  );
}
