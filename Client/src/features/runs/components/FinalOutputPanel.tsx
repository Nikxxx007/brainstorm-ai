"use client";

import { Check, Clipboard } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function FinalOutputPanel({
  finalOutput,
  exportedMarkdownPath
}: {
  finalOutput?: string | null;
  exportedMarkdownPath?: string | null;
}) {
  const [copied, setCopied] = useState(false);

  if (!finalOutput) {
    return (
      <Card className="border-dashed">
        <CardContent className="p-5 text-sm text-muted-foreground">
          Final output will appear here when the workflow is finalized.
        </CardContent>
      </Card>
    );
  }

  async function copyOutput() {
    await navigator.clipboard.writeText(finalOutput ?? "");
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1400);
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <CardTitle>Final Output</CardTitle>
          <Button variant="outline" onClick={() => void copyOutput()}>
            {copied ? <Check className="h-4 w-4" /> : <Clipboard className="h-4 w-4" />}
            {copied ? "Copied" : "Copy Output"}
          </Button>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="rounded-md border bg-background/70 p-4">
          <pre className="whitespace-pre-wrap font-sans text-sm leading-7">{finalOutput}</pre>
        </div>
        {exportedMarkdownPath && (
          <div className="rounded-md bg-muted p-3 font-mono text-xs text-muted-foreground">
            Saved to {exportedMarkdownPath}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
