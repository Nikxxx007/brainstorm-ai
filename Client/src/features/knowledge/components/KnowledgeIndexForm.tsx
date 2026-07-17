"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Database, Loader2 } from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useIndexKnowledge } from "@/features/knowledge/hooks/useKnowledge";

const indexSchema = z.object({
  path: z.string().min(1, "Vault path is required."),
  force: z.boolean()
});

type IndexValues = z.infer<typeof indexSchema>;

export function KnowledgeIndexForm() {
  const indexKnowledge = useIndexKnowledge();
  const form = useForm<IndexValues>({
    resolver: zodResolver(indexSchema),
    defaultValues: {
      path: "",
      force: false
    }
  });

  async function onSubmit(values: IndexValues) {
    await indexKnowledge.mutateAsync(values);
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Index Obsidian Vault</CardTitle>
        <p className="text-sm text-muted-foreground">
          The local backend must be able to read this path from its own filesystem.
        </p>
      </CardHeader>
      <CardContent>
        <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)}>
          <div className="space-y-2">
            <Label htmlFor="vault-path">Vault path</Label>
            <Input id="vault-path" placeholder="/Users/you/ObsidianVault" {...form.register("path")} />
            {form.formState.errors.path && (
              <p className="text-sm text-destructive">{form.formState.errors.path.message}</p>
            )}
          </div>

          <label className="flex items-center gap-2 text-sm font-semibold">
            <Checkbox checked={form.watch("force")} onChange={(event) => form.setValue("force", event.currentTarget.checked)} />
            Force reindex
          </label>

          <Button type="submit" disabled={indexKnowledge.isPending}>
            {indexKnowledge.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Database className="h-4 w-4" />}
            Index Knowledge
          </Button>

          {indexKnowledge.isError && (
            <p className="rounded-md border border-destructive/25 bg-destructive/10 p-3 text-sm text-destructive">
              {indexKnowledge.error.message}
            </p>
          )}

          {indexKnowledge.data && (
            <div className="grid gap-3 rounded-md border bg-background/70 p-3 text-sm md:grid-cols-3">
              <div>
                <p className="font-bold">{indexKnowledge.data.indexed_files ?? 0}</p>
                <p className="text-muted-foreground">indexed files</p>
              </div>
              <div>
                <p className="font-bold">{indexKnowledge.data.skipped_files ?? 0}</p>
                <p className="text-muted-foreground">skipped files</p>
              </div>
              <div>
                <p className="font-bold">{indexKnowledge.data.chunks_created ?? 0}</p>
                <p className="text-muted-foreground">chunks created</p>
              </div>
            </div>
          )}
        </form>
      </CardContent>
    </Card>
  );
}
