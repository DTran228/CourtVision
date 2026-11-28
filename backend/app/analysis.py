"""Read-only automatic report, separate from optional user review snapshots."""
from cv.src.contract import counts


def automatic_analysis(result):
    """No deployed model is qualified for moving-camera games yet.

    Event-local geometry and successful decoding cannot establish missed-shot
    recall, replay deduplication or whole-game coverage. Only representative,
    independently labeled evaluation can justify a future qualified path.
    """
    summary = counts(result["events"])
    reasons = ["moving_camera_game_accuracy_not_validated", "whole_clip_attempt_coverage_not_validated",
               "replay_deduplication_not_validated", "field_goals_and_free_throws_not_distinguished"]
    if not result["events"]:
        reasons.append("no_candidates")
    if summary["unknown"]:
        reasons.append("unresolved_outcomes")
    return {"status": "not_qualified", "scope": "uploaded_clip", "requires_user_review": False,
            "candidate_summary": summary, "final_statistics": None,
            "reason_codes": reasons,
            "duration_seconds": result["timebase"]["duration_seconds"],
            "processing_seconds": result.get("timings", {}).get("pipeline_seconds"),
            "message": "Automatic candidates are available. Reliable final game statistics are not available for this model."}
