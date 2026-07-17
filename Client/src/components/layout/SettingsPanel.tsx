"use client";

import { RefreshCw, Server } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { getApiBaseUrl } from "@/lib/api/client";
import { useHealth } from "@/lib/api/useHealth";

export function SettingsPanel() {
  const healthQuery = useHealth();
  const healthy = healthQuery.data?.ok === true || healthQuery.data?.status === "ok";

  return (
    <div className="grid gap-5 xl:grid-cols-[1fr_420px]">
      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <CardTitle>Backend Status</CardTitle>
            <Badge variant={healthy ? "default" : healthQuery.isError ? "destructive" : "secondary"}>
              {healthy ? "online" : healthQuery.isError ? "offline" : "checking"}
            </Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="rounded-md border bg-background/70 p-4">
            <p className="mb-1 flex items-center gap-2 text-sm font-bold">
              <Server className="h-4 w-4 text-primary" />
              API Base URL
            </p>
            <p className="font-mono text-sm text-muted-foreground">{getApiBaseUrl()}</p>
          </div>
          {healthQuery.data && (
            <pre className="max-h-80 overflow-auto rounded-md bg-background p-4 font-mono text-xs leading-5 text-muted-foreground">
              {JSON.stringify(healthQuery.data, null, 2)}
            </pre>
          )}
          {healthQuery.isError && (
            <p className="rounded-md border border-destructive/25 bg-destructive/10 p-3 text-sm text-destructive">
              {healthQuery.error.message}
            </p>
          )}
          <Button variant="outline" onClick={() => void healthQuery.refetch()}>
            <RefreshCw className="h-4 w-4" />
            Recheck
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Configuration Notes</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3 text-sm leading-6 text-muted-foreground">
          <p>Set NEXT_PUBLIC_API_BASE_URL in .env.local to point at the workflow backend.</p>
          <p>API keys are intentionally not shown in the frontend.</p>
          <p>Knowledge vault paths are handled by the backend because it must have local filesystem access.</p>
        </CardContent>
      </Card>
    </div>
  );
}
