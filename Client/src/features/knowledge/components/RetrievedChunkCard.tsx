"use client";

import { ChevronDown, ChevronRight, FileText } from "lucide-react";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { truncateText } from "@/lib/utils/text";
import type { RetrievedChunk } from "@/lib/types/api";

export function RetrievedChunkCard({ chunk }: { chunk: RetrievedChunk }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <Card>
      <CardContent className="space-y-3 p-4">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="flex items-center gap-2 text-sm font-bold">
              <FileText className="h-4 w-4 shrink-0 text-primary" />
              {chunk.title || "Untitled source"}
            </p>
            <p className="mt-1 truncate font-mono text-xs text-muted-foreground">{chunk.source_path}</p>
          </div>
          <Badge variant="secondary">{Math.round(chunk.score * 100)}%</Badge>
        </div>
        <p className="text-sm leading-6 text-muted-foreground">
          {expanded ? chunk.text : truncateText(chunk.text, 220)}
        </p>
        <Button size="sm" variant="ghost" onClick={() => setExpanded((value) => !value)}>
          {expanded ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
          {expanded ? "Collapse" : "Expand"}
        </Button>
      </CardContent>
    </Card>
  );
}
