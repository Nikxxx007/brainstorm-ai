"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Loader2, Wand2 } from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import type { Question } from "@/lib/types/api";

const answerSchema = z.object({
  answers: z.record(z.string()).refine(
    (answers) => Object.values(answers).some((answer) => answer.trim().length > 0),
    "Answer at least one question."
  )
});

type AnswerFormValues = z.infer<typeof answerSchema>;

export function AnswerForm({
  questions,
  onSubmitAnswers,
  submitting,
  disabledReason
}: {
  runId: string;
  questions: Question[];
  onSubmitAnswers: (answers: Array<{ question_id: string; answer_text: string }>) => Promise<void>;
  submitting?: boolean;
  disabledReason?: string;
}) {
  const openQuestions = questions.filter((question) => question.status === "open");
  const form = useForm<AnswerFormValues>({
    resolver: zodResolver(answerSchema),
    defaultValues: {
      answers: Object.fromEntries(openQuestions.map((question) => [question.id, ""]))
    }
  });
  const answerErrorMessage =
    typeof form.formState.errors.answers?.message === "string"
      ? form.formState.errors.answers.message
      : undefined;

  if (openQuestions.length === 0) {
    return null;
  }

  async function onSubmit(values: AnswerFormValues) {
    const answers = Object.entries(values.answers)
      .filter(([, answer]) => answer.trim().length > 0)
      .map(([question_id, answer_text]) => ({
        question_id,
        answer_text: answer_text.trim()
      }));

    await onSubmitAnswers(answers);
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Answer and Refine</CardTitle>
      </CardHeader>
      <CardContent>
        <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)}>
          {openQuestions.map((question) => (
            <div key={question.id} className="space-y-2">
              <Label htmlFor={`answer-${question.id}`}>{question.question_text}</Label>
              <Textarea
                id={`answer-${question.id}`}
                placeholder="Add the constraint, preference, or missing detail..."
                {...form.register(`answers.${question.id}`)}
              />
            </div>
          ))}

          {answerErrorMessage && <p className="text-sm text-destructive">{answerErrorMessage}</p>}

          {disabledReason && (
            <p className="rounded-md border border-accent/25 bg-accent/10 p-3 text-sm text-accent">
              {disabledReason}
            </p>
          )}

          <Button type="submit" disabled={submitting || Boolean(disabledReason)}>
            {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />}
            {submitting ? "Refining and evaluating..." : "Refine Selected Concept"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
