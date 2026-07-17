import { getApiBaseUrl } from "@/lib/api/client";

export function TopBar({ sidebarToggle }: { sidebarToggle: React.ReactNode }) {
  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b bg-background/82 px-5 backdrop-blur lg:px-8">
      <div className="flex items-center gap-3">
        {sidebarToggle}
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-muted-foreground">AI Creative Workflow</p>
          <p className="text-sm text-muted-foreground">Project, context, concepts, evaluation, output</p>
        </div>
      </div>
      <div className="hidden rounded-md border bg-surface px-3 py-2 font-mono text-xs text-muted-foreground md:block">
        {getApiBaseUrl()}
      </div>
    </header>
  );
}
