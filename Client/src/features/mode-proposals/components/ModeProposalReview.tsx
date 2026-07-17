"use client";

import { CheckCircle2, Loader2, Plus, RefreshCw, Save, Trash2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { ExtractedIntentPanel } from "@/features/runs/components/ExtractedIntentPanel";
import type { GeneratedModeConfig, ModeProposal } from "@/lib/types/api";

interface ModeProposalReviewProps {
  proposal: ModeProposal;
  saving?: boolean;
  regenerating?: boolean;
  accepting?: boolean;
  starting?: boolean;
  error?: string | null;
  onSave: (config: GeneratedModeConfig) => Promise<void>;
  onRegenerate: (feedback?: string) => Promise<void>;
  onAccept: (config: GeneratedModeConfig) => Promise<void>;
}

type StringArrayPath =
  | "required_inputs"
  | "retrieval.folders"
  | "retrieval.tags"
  | "generation.output_format"
  | "clarification.question_focus"
  | "refinement.style_rules";

const defaultModeConfig: GeneratedModeConfig = {
  key: "auto-workflow",
  name: "Auto-generated Workflow",
  description: "",
  auto_generated: true,
  required_inputs: [],
  retrieval: {
    folders: [],
    tags: [],
    max_chunks: 8
  },
  research: {
    web_search_enabled: false,
    max_results: 5,
    search_depth: "basic"
  },
  generation: {
    concepts_count: 3,
    output_format: ["title", "angle", "summary", "risks", "questions"]
  },
  clarification: {
    max_questions: 3,
    question_focus: []
  },
  refinement: {
    style_rules: []
  },
  quality_criteria: [],
  save: {
    output_folder: "Generated/Auto",
    filename_template: "{date}-{slug}.md"
  }
};

function withDefaults(config: GeneratedModeConfig): GeneratedModeConfig {
  return {
    ...defaultModeConfig,
    ...config,
    description: config.description ?? "",
    required_inputs: config.required_inputs ?? [],
    retrieval: {
      ...defaultModeConfig.retrieval,
      ...(config.retrieval ?? {})
    },
    research: {
      ...defaultModeConfig.research,
      ...(config.research ?? {})
    },
    generation: {
      ...defaultModeConfig.generation,
      ...(config.generation ?? {})
    },
    clarification: {
      ...defaultModeConfig.clarification,
      ...(config.clarification ?? {})
    },
    refinement: {
      ...defaultModeConfig.refinement,
      ...(config.refinement ?? {})
    },
    quality_criteria: config.quality_criteria ?? [],
    save: {
      ...defaultModeConfig.save,
      ...(config.save ?? {})
    }
  };
}

function splitListValue(value: string) {
  return value
    .split("\n")
    .map((item) => item.trim())
    .filter(Boolean);
}

function joinListValue(values: string[]) {
  return values.join("\n");
}

function clampNumber(value: number, min: number, max: number) {
  if (Number.isNaN(value)) {
    return min;
  }

  return Math.min(max, Math.max(min, value));
}

function getListValue(config: GeneratedModeConfig, path: StringArrayPath) {
  switch (path) {
    case "required_inputs":
      return config.required_inputs;
    case "retrieval.folders":
      return config.retrieval.folders;
    case "retrieval.tags":
      return config.retrieval.tags;
    case "generation.output_format":
      return config.generation.output_format;
    case "clarification.question_focus":
      return config.clarification.question_focus;
    case "refinement.style_rules":
      return config.refinement.style_rules;
  }
}

function setListValue(config: GeneratedModeConfig, path: StringArrayPath, values: string[]) {
  switch (path) {
    case "required_inputs":
      return { ...config, required_inputs: values };
    case "retrieval.folders":
      return { ...config, retrieval: { ...config.retrieval, folders: values } };
    case "retrieval.tags":
      return { ...config, retrieval: { ...config.retrieval, tags: values } };
    case "generation.output_format":
      return { ...config, generation: { ...config.generation, output_format: values } };
    case "clarification.question_focus":
      return { ...config, clarification: { ...config.clarification, question_focus: values } };
    case "refinement.style_rules":
      return { ...config, refinement: { ...config.refinement, style_rules: values } };
  }
}

function ListTextarea({
  label,
  helper,
  value,
  onChange
}: {
  label: string;
  helper?: string;
  value: string[];
  onChange: (value: string[]) => void;
}) {
  return (
    <div className="space-y-2">
      <Label>{label}</Label>
      <Textarea
        className="min-h-24"
        value={joinListValue(value)}
        onChange={(event) => onChange(splitListValue(event.target.value))}
      />
      {helper && <p className="text-xs leading-5 text-muted-foreground">{helper}</p>}
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="rounded-md border bg-background/70 p-4">
      <h3 className="mb-4 text-sm font-bold">{title}</h3>
      <div className="grid gap-4 md:grid-cols-2">{children}</div>
    </section>
  );
}

function getExtendedIntentPreview(prompt: string, config: GeneratedModeConfig) {
  const missingInputs =
    config.required_inputs.length > 0
      ? config.required_inputs.map((input) => ({
          field: input,
          why_it_matters: "This detail may affect the final output and should be answered or inferred carefully."
        }))
      : ["No missing required information was flagged by this proposal."];
  const clarificationFocus =
    config.clarification.question_focus.length > 0
      ? config.clarification.question_focus
      : ["Use the prompt context to decide whether follow-up questions are needed."];
  const knowledgeScope = [
    config.retrieval.folders.length > 0
      ? `Folders: ${config.retrieval.folders.join(", ")}`
      : "No specific knowledge folders selected.",
    config.retrieval.tags.length > 0
      ? `Tags: ${config.retrieval.tags.join(", ")}`
      : "No specific knowledge tags selected.",
    `Read up to ${config.retrieval.max_chunks} knowledge chunks.`
  ];

  return {
    request: {
      original_prompt: prompt
    },
    missing_information: {
      items: missingInputs,
      likely_follow_up_topics: clarificationFocus
    },
    context_plan: {
      knowledge_scope: knowledgeScope,
      web_research: config.research.web_search_enabled
        ? `Enabled, ${config.research.search_depth} depth, up to ${config.research.max_results} results.`
        : "Disabled unless the mode is regenerated or edited."
    },
    response_plan: {
      concept_options: config.generation.concepts_count,
      expected_output_parts: config.generation.output_format,
      follow_up_question_limit: config.clarification.max_questions,
      style_notes:
        config.refinement.style_rules.length > 0
          ? config.refinement.style_rules
          : ["No extra style rules were generated."]
    }
  };
}

function getVisibleExtendedIntentPreview(prompt: string, config: GeneratedModeConfig) {
  const preview = getExtendedIntentPreview(prompt, config);

  return {
    request: preview.request,
    missing_information: preview.missing_information
  };
}

export function ModeProposalReview({
  proposal,
  saving,
  regenerating,
  accepting,
  starting,
  error,
  onSave,
  onRegenerate,
  onAccept
}: ModeProposalReviewProps) {
  const [draft, setDraft] = useState<GeneratedModeConfig>(() => withDefaults(proposal.mode_config));
  const [feedback, setFeedback] = useState("");

  useEffect(() => {
    setDraft(withDefaults(proposal.mode_config));
  }, [proposal]);

  const busy = Boolean(saving || regenerating || accepting || starting);
  const warnings = useMemo(() => {
    const items: string[] = [];
    if (!draft.save.output_folder.startsWith("Generated/Auto")) {
      items.push("Save folder should start with Generated/Auto.");
    }
    if (draft.quality_criteria.length < 3) {
      items.push("At least 3 quality criteria are recommended.");
    }
    return items;
  }, [draft.quality_criteria.length, draft.save.output_folder]);

  function updateList(path: StringArrayPath, values: string[]) {
    setDraft((current) => setListValue(current, path, values));
  }

  function updateCriterion(index: number, field: "key" | "description", value: string) {
    setDraft((current) => ({
      ...current,
      quality_criteria: current.quality_criteria.map((criterion, currentIndex) =>
        currentIndex === index ? { ...criterion, [field]: value } : criterion
      )
    }));
  }

  function addCriterion() {
    setDraft((current) => ({
      ...current,
      quality_criteria: [...current.quality_criteria, { key: "new_criterion", description: "" }]
    }));
  }

  function removeCriterion(index: number) {
    setDraft((current) => ({
      ...current,
      quality_criteria: current.quality_criteria.filter((_, currentIndex) => currentIndex !== index)
    }));
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle>Review Generated Mode</CardTitle>
            <p className="mt-2 text-sm text-muted-foreground">
              Revision {proposal.revision} · Status {proposal.status}
            </p>
          </div>
          <Badge variant="accent">Auto mode proposal</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-5">
        <ExtractedIntentPanel
          title="Extended Intent"
          description="Prompt interpretation, missing information, and execution notes before the run starts."
          helpText="This preview avoids repeating the editable mode fields. Use it to check missing information and workflow assumptions before accepting the generated mode."
          extractedIntent={getVisibleExtendedIntentPreview(proposal.input_prompt, draft)}
          rawIntent={getExtendedIntentPreview(proposal.input_prompt, draft)}
        />

        <Section title="Mode Identity">
          <div className="space-y-2">
            <Label htmlFor="proposal-key">Mode key</Label>
            <Input
              id="proposal-key"
              value={draft.key}
              onChange={(event) => setDraft((current) => ({ ...current, key: event.target.value }))}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="proposal-name">Mode name</Label>
            <Input
              id="proposal-name"
              value={draft.name}
              onChange={(event) => setDraft((current) => ({ ...current, name: event.target.value }))}
            />
          </div>
          <div className="space-y-2 md:col-span-2">
            <Label htmlFor="proposal-description">Description</Label>
            <Textarea
              id="proposal-description"
              value={draft.description ?? ""}
              onChange={(event) => setDraft((current) => ({ ...current, description: event.target.value }))}
            />
          </div>
          <ListTextarea
            label="Required inputs"
            value={getListValue(draft, "required_inputs")}
            onChange={(value) => updateList("required_inputs", value)}
            helper="One input per line."
          />
        </Section>

        <Section title="Retrieval">
          <ListTextarea
            label="Folders"
            value={getListValue(draft, "retrieval.folders")}
            onChange={(value) => updateList("retrieval.folders", value)}
          />
          <ListTextarea
            label="Tags"
            value={getListValue(draft, "retrieval.tags")}
            onChange={(value) => updateList("retrieval.tags", value)}
          />
          <div className="space-y-2">
            <Label htmlFor="max-chunks">Max chunks</Label>
            <Input
              id="max-chunks"
              min={1}
              max={20}
              type="number"
              value={draft.retrieval.max_chunks}
              onChange={(event) =>
                setDraft((current) => ({
                  ...current,
                  retrieval: {
                    ...current.retrieval,
                    max_chunks: clampNumber(Number(event.target.value), 1, 20)
                  }
                }))
              }
            />
          </div>
        </Section>

        <Section title="Web Research">
          <label className="flex items-center gap-2 text-sm font-semibold">
            <Checkbox
              checked={draft.research.web_search_enabled}
              onChange={(event) =>
                setDraft((current) => ({
                  ...current,
                  research: {
                    ...current.research,
                    web_search_enabled: event.currentTarget.checked
                  }
                }))
              }
            />
            Web search enabled
          </label>
          <div className="space-y-2">
            <Label htmlFor="max-results">Max results</Label>
            <Input
              id="max-results"
              min={1}
              max={10}
              type="number"
              value={draft.research.max_results}
              onChange={(event) =>
                setDraft((current) => ({
                  ...current,
                  research: {
                    ...current.research,
                    max_results: clampNumber(Number(event.target.value), 1, 10)
                  }
                }))
              }
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="search-depth">Search depth</Label>
            <Select
              id="search-depth"
              value={draft.research.search_depth}
              onChange={(event) =>
                setDraft((current) => ({
                  ...current,
                  research: { ...current.research, search_depth: event.target.value }
                }))
              }
            >
              <option value="basic">basic</option>
              <option value="advanced">advanced</option>
            </Select>
          </div>
        </Section>

        <Section title="Generation And Clarification">
          <div className="space-y-2">
            <Label htmlFor="concept-count">Concept count</Label>
            <Input
              id="concept-count"
              min={1}
              max={5}
              type="number"
              value={draft.generation.concepts_count}
              onChange={(event) =>
                setDraft((current) => ({
                  ...current,
                  generation: {
                    ...current.generation,
                    concepts_count: clampNumber(Number(event.target.value), 1, 5)
                  }
                }))
              }
            />
          </div>
          <ListTextarea
            label="Output format"
            value={getListValue(draft, "generation.output_format")}
            onChange={(value) => updateList("generation.output_format", value)}
          />
          <div className="space-y-2">
            <Label htmlFor="max-questions">Max questions</Label>
            <Input
              id="max-questions"
              min={0}
              max={5}
              type="number"
              value={draft.clarification.max_questions}
              onChange={(event) =>
                setDraft((current) => ({
                  ...current,
                  clarification: {
                    ...current.clarification,
                    max_questions: clampNumber(Number(event.target.value), 0, 5)
                  }
                }))
              }
            />
          </div>
          <ListTextarea
            label="Question focus"
            value={getListValue(draft, "clarification.question_focus")}
            onChange={(value) => updateList("clarification.question_focus", value)}
          />
        </Section>

        <Section title="Refinement And Save">
          <ListTextarea
            label="Style rules"
            value={getListValue(draft, "refinement.style_rules")}
            onChange={(value) => updateList("refinement.style_rules", value)}
          />
          <div className="space-y-2">
            <Label htmlFor="output-folder">Output folder</Label>
            <Input
              id="output-folder"
              value={draft.save.output_folder}
              onChange={(event) =>
                setDraft((current) => ({
                  ...current,
                  save: { ...current.save, output_folder: event.target.value }
                }))
              }
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="filename-template">Filename template</Label>
            <Input
              id="filename-template"
              value={draft.save.filename_template}
              onChange={(event) =>
                setDraft((current) => ({
                  ...current,
                  save: { ...current.save, filename_template: event.target.value }
                }))
              }
            />
          </div>
        </Section>

        <section className="rounded-md border bg-background/70 p-4">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <h3 className="text-sm font-bold">Quality Criteria</h3>
            <Button type="button" size="sm" variant="outline" onClick={addCriterion}>
              <Plus className="h-4 w-4" />
              Add criterion
            </Button>
          </div>
          <div className="space-y-3">
            {draft.quality_criteria.map((criterion, index) => (
              <div key={`${criterion.key}-${index}`} className="grid gap-3 rounded-md border bg-surface p-3 md:grid-cols-[180px_1fr_auto]">
                <Input
                  aria-label="Criterion key"
                  value={criterion.key}
                  onChange={(event) => updateCriterion(index, "key", event.target.value)}
                />
                <Input
                  aria-label="Criterion description"
                  value={criterion.description}
                  onChange={(event) => updateCriterion(index, "description", event.target.value)}
                />
                <Button type="button" size="icon" variant="ghost" onClick={() => removeCriterion(index)}>
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            ))}
            {draft.quality_criteria.length === 0 && (
              <p className="rounded-md border border-dashed p-3 text-sm text-muted-foreground">
                No quality criteria were generated. Add at least three before using this mode.
              </p>
            )}
          </div>
        </section>

        {warnings.length > 0 && (
          <div className="rounded-md border border-accent/30 bg-accent/10 p-3 text-sm text-accent">
            {warnings.map((warning) => (
              <p key={warning}>{warning}</p>
            ))}
          </div>
        )}

        <div className="space-y-2">
          <Label htmlFor="regeneration-feedback">Regeneration feedback</Label>
          <Textarea
            id="regeneration-feedback"
            placeholder="Make it more focused on B2B SaaS launch planning."
            value={feedback}
            onChange={(event) => setFeedback(event.target.value)}
          />
        </div>

        {error && (
          <p className="rounded-md border border-destructive/25 bg-destructive/10 p-3 text-sm text-destructive">
            {error}
          </p>
        )}

        <div className="flex flex-wrap gap-2">
          <Button type="button" variant="outline" disabled={busy} onClick={() => void onSave(draft)}>
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save edits
          </Button>
          <Button
            type="button"
            variant="outline"
            disabled={busy}
            onClick={() => void onRegenerate(feedback.trim() || undefined)}
          >
            {regenerating ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
            Regenerate
          </Button>
          <Button type="button" disabled={busy} onClick={() => void onAccept(draft)}>
            {accepting || starting ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <CheckCircle2 className="h-4 w-4" />
            )}
            {starting ? "Starting workflow..." : "Use this mode"}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
