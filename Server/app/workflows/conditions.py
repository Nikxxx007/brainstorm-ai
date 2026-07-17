from app.workflows.state import CreativeWorkflowState


def should_improve(state: CreativeWorkflowState) -> str:
    evaluation = state.get("evaluation")
    improvement_count = state.get("improvement_count", 0)
    max_improvements = state.get("max_improvements", 2)

    if not evaluation:
        return "save"

    total_score = evaluation.get("total_score", 0)

    if total_score < 4.0 and improvement_count < max_improvements:
        return "improve"

    return "save"
