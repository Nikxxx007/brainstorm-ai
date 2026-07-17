import { CircleHelp } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Question } from "@/lib/types/api";

export function QuestionsPanel({ questions }: { questions: Question[] }) {
  if (questions.length === 0) {
    return null;
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Clarification Questions</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {questions.map((question) => (
          <div key={question.id} className="rounded-md border bg-background/70 p-3">
            <div className="mb-2 flex items-start justify-between gap-3">
              <p className="flex gap-2 text-sm font-semibold">
                <CircleHelp className="mt-0.5 h-4 w-4 shrink-0 text-accent" />
                {question.question_text}
              </p>
              <Badge variant={question.status === "open" ? "accent" : "secondary"}>{question.status}</Badge>
            </div>
            {question.reason && <p className="pl-6 text-sm leading-6 text-muted-foreground">{question.reason}</p>}
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
