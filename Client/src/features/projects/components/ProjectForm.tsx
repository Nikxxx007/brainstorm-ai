"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { ArrowLeft, Loader2, Save } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { useCreateProject } from "@/features/projects/hooks/useProjects";

const projectSchema = z.object({
  name: z.string().min(2, "Name must be at least 2 characters."),
  description: z.string().optional(),
  goal: z.string().optional()
});

type ProjectFormValues = z.infer<typeof projectSchema>;

export function ProjectForm() {
  const router = useRouter();
  const createProject = useCreateProject();
  const form = useForm<ProjectFormValues>({
    resolver: zodResolver(projectSchema),
    defaultValues: {
      name: "",
      description: "",
      goal: ""
    }
  });

  async function onSubmit(values: ProjectFormValues) {
    const project = await createProject.mutateAsync({
      name: values.name,
      description: values.description || null,
      goal: values.goal || null
    });
    router.push(`/projects/${project.id}`);
  }

  return (
    <Card className="max-w-3xl">
      <CardHeader>
        <CardTitle>Create Project</CardTitle>
      </CardHeader>
      <CardContent>
        <form className="space-y-5" onSubmit={form.handleSubmit(onSubmit)}>
          <div className="space-y-2">
            <Label htmlFor="name">Name</Label>
            <Input id="name" placeholder="Launch narrative, research series, campaign..." {...form.register("name")} />
            {form.formState.errors.name && (
              <p className="text-sm text-destructive">{form.formState.errors.name.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="description">Description</Label>
            <Textarea
              id="description"
              placeholder="What is this creative project about?"
              {...form.register("description")}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="goal">Goal</Label>
            <Textarea
              id="goal"
              placeholder="What outcome should the workflow help produce?"
              {...form.register("goal")}
            />
          </div>

          {createProject.isError && (
            <p className="rounded-md border border-destructive/25 bg-destructive/10 p-3 text-sm text-destructive">
              {createProject.error.message}
            </p>
          )}

          <div className="flex flex-wrap gap-2">
            <Button type="submit" disabled={createProject.isPending}>
              {createProject.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
              Create Project
            </Button>
            <Button asChild variant="outline">
              <Link href="/projects">
                <ArrowLeft className="h-4 w-4" />
                Cancel
              </Link>
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
