"use client";

import { Braces, Info } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { titleFromKey } from "@/lib/utils/text";

function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

function primitiveToText(value: unknown) {
  if (value === null || value === undefined || value === "") {
    return "Not specified";
  }

  if (typeof value === "boolean") {
    return value ? "Yes" : "No";
  }

  return String(value);
}

function IntentHelp({ helpText }: { helpText: string }) {
  return (
    <span className="group relative inline-flex">
      <button
        type="button"
        aria-label="About extracted intent"
        className="grid h-7 w-7 place-items-center rounded-md border bg-surface text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
      >
        <Info className="h-3.5 w-3.5" />
      </button>
      <span className="pointer-events-none absolute left-0 top-9 z-20 w-72 rounded-md border bg-surface p-3 text-left text-xs leading-5 text-muted-foreground opacity-0 shadow-panel transition-opacity group-hover:opacity-100 group-focus-within:opacity-100">
        {helpText}
      </span>
    </span>
  );
}

function IntentValue({ value }: { value: unknown }) {
  if (Array.isArray(value)) {
    if (value.length === 0) {
      return <p className="text-sm text-muted-foreground">None</p>;
    }

    if (value.every((item) => !isRecord(item) && !Array.isArray(item))) {
      return (
        <div className="flex flex-wrap gap-2">
          {value.map((item, index) => (
            <Badge key={`${String(item)}-${index}`} variant="secondary">
              {primitiveToText(item)}
            </Badge>
          ))}
        </div>
      );
    }

    return (
      <div className="space-y-2">
        {value.map((item, index) => (
          <div key={index} className="rounded-md border bg-surface p-3">
            <IntentValue value={item} />
          </div>
        ))}
      </div>
    );
  }

  if (isRecord(value)) {
    const entries = Object.entries(value);
    if (entries.length === 0) {
      return <p className="text-sm text-muted-foreground">None</p>;
    }

    return (
      <div className="space-y-2">
        {entries.map(([key, nestedValue]) => (
          <div key={key} className="grid gap-1 rounded-md border bg-surface p-3 md:grid-cols-[150px_1fr]">
            <p className="text-xs font-bold uppercase tracking-[0.12em] text-muted-foreground">
              {titleFromKey(key)}
            </p>
            <IntentValue value={nestedValue} />
          </div>
        ))}
      </div>
    );
  }

  return <p className="break-words text-sm leading-6 text-foreground">{primitiveToText(value)}</p>;
}

export function ExtractedIntentPanel({
  extractedIntent,
  rawIntent,
  title = "Extracted Intent",
  description = "Readable summary of how the prompt was interpreted.",
  helpText = "This section shows how the backend interpreted the prompt before retrieval and concept generation. Use it to spot wrong assumptions, missing constraints, or a mismatched audience before trusting the output."
}: {
  extractedIntent: Record<string, unknown>;
  rawIntent?: Record<string, unknown>;
  title?: string;
  description?: string;
  helpText?: string;
}) {
  const entries = Object.entries(extractedIntent);

  if (entries.length === 0) {
    return null;
  }

  return (
    <div className="rounded-md border bg-background/70 p-4">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">{title}</p>
          <p className="mt-1 text-sm text-muted-foreground">{description}</p>
        </div>
        <IntentHelp helpText={helpText} />
      </div>

      <div className="grid gap-3">
        {entries.map(([key, value]) => (
          <section key={key} className="rounded-md border bg-background p-3">
            <p className="mb-2 text-xs font-bold uppercase tracking-[0.12em] text-muted-foreground">
              {titleFromKey(key)}
            </p>
            <IntentValue value={value} />
          </section>
        ))}
      </div>

      <details className="mt-4 rounded-md border bg-surface">
        <summary className="flex cursor-pointer items-center gap-2 px-3 py-2 text-sm font-semibold text-muted-foreground">
          <Braces className="h-4 w-4" />
          Raw JSON
        </summary>
        <pre className="max-h-80 overflow-auto whitespace-pre-wrap border-t p-3 font-mono text-xs leading-5 text-muted-foreground">
          {JSON.stringify(rawIntent ?? extractedIntent, null, 2)}
        </pre>
      </details>
    </div>
  );
}
