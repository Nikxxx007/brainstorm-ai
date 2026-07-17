"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Loader2, Search } from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { RetrievedChunkCard } from "@/features/knowledge/components/RetrievedChunkCard";
import { useSearchKnowledge } from "@/features/knowledge/hooks/useKnowledge";
import { useModes } from "@/features/modes/hooks/useModes";
import { useProjects } from "@/features/projects/hooks/useProjects";

const searchSchema = z.object({
  query: z.string().min(2, "Search query is required."),
  mode_key: z.string().optional(),
  project_id: z.string().optional(),
  limit: z.coerce.number().min(1).max(20)
});

type SearchValues = z.infer<typeof searchSchema>;

export function KnowledgeSearchPanel() {
  const modesQuery = useModes();
  const projectsQuery = useProjects();
  const searchKnowledge = useSearchKnowledge();
  const form = useForm<SearchValues>({
    resolver: zodResolver(searchSchema),
    defaultValues: {
      query: "",
      mode_key: "",
      project_id: "",
      limit: 8
    }
  });

  async function onSubmit(values: SearchValues) {
    await searchKnowledge.mutateAsync({
      query: values.query,
      mode_key: values.mode_key || undefined,
      project_id: values.project_id || undefined,
      limit: values.limit
    });
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Search Knowledge</CardTitle>
        <p className="text-sm text-muted-foreground">Test retrieval before running a full creative workflow.</p>
      </CardHeader>
      <CardContent>
        <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)}>
          <div className="space-y-2">
            <Label htmlFor="query">Query</Label>
            <Input id="query" placeholder="SQL optimization architecture" {...form.register("query")} />
            {form.formState.errors.query && (
              <p className="text-sm text-destructive">{form.formState.errors.query.message}</p>
            )}
          </div>

          <div className="grid gap-3 md:grid-cols-3">
            <div className="space-y-2">
              <Label htmlFor="mode_key">Mode filter</Label>
              <Select id="mode_key" {...form.register("mode_key")}>
                <option value="">Any mode</option>
                {(modesQuery.data ?? []).map((mode) => (
                  <option key={mode.key} value={mode.key}>
                    {mode.name}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="project_id">Project filter</Label>
              <Select id="project_id" {...form.register("project_id")}>
                <option value="">Any project</option>
                {(projectsQuery.data ?? []).map((project) => (
                  <option key={project.id} value={project.id}>
                    {project.name}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="limit">Limit</Label>
              <Input id="limit" min={1} max={20} type="number" {...form.register("limit")} />
            </div>
          </div>

          <Button type="submit" disabled={searchKnowledge.isPending}>
            {searchKnowledge.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            Search Knowledge
          </Button>

          {searchKnowledge.isError && (
            <p className="rounded-md border border-destructive/25 bg-destructive/10 p-3 text-sm text-destructive">
              {searchKnowledge.error.message}
            </p>
          )}
        </form>

        {searchKnowledge.data && (
          <div className="mt-5 space-y-3">
            <h3 className="text-sm font-bold">Search Results</h3>
            {searchKnowledge.data.chunks.length > 0 ? (
              searchKnowledge.data.chunks.map((chunk) => <RetrievedChunkCard key={chunk.chunk_id} chunk={chunk} />)
            ) : (
              <p className="rounded-md border border-dashed p-3 text-sm text-muted-foreground">
                No matching chunks returned.
              </p>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
