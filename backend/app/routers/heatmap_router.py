from fastapi import APIRouter, Depends
from app.auth import require_roles
from app.database import db_session

router = APIRouter(prefix="/api/heatmap", tags=["heatmap"])


@router.get("")
def get_confusion_heatmap(current_user: dict = Depends(require_roles(["faculty"]))):
    """
    Return strictly anonymous weekly topic-level confusion counts.
    No student names, IDs, or chat questions exist in this table or response.
    """
    with db_session() as conn:
        raw_rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT subject, topic, week_label, COUNT(*) AS count
                FROM anonymous_confusion_logs
                GROUP BY subject, topic, week_label
                ORDER BY subject, topic, week_label
                """
            ).fetchall()
        ]

    weeks = ["Week 1", "Week 2", "Week 3", "Week 4"]
    topic_map = {}
    for r in raw_rows:
        key = (r["subject"], r["topic"])
        if key not in topic_map:
            topic_map[key] = {
                "subject": r["subject"],
                "topic": r["topic"],
                "weeks": {w: 0 for w in weeks},
                "total": 0,
            }
        w_label = r["week_label"] if r["week_label"] in topic_map[key]["weeks"] else "Week 4"
        topic_map[key]["weeks"][w_label] += r["count"]
        topic_map[key]["total"] += r["count"]

    heatmap_rows = sorted(topic_map.values(), key=lambda x: x["total"], reverse=True)
    reteach_list = [
        {
            "subject": row["subject"],
            "topic": row["topic"],
            "total_doubts": row["total"],
            "latest_week_doubts": row["weeks"].get("Week 4", 0),
            "recommendation": (
                "High priority for a 10-minute step-by-step recap in next class"
                if row["total"] >= 15
                else "Include a quick worked example during review"
            ),
        }
        for row in heatmap_rows
        if row["total"] >= 8
    ]

    return {
        "privacy_note": "100% anonymous topic-level counts only. No student names or raw questions are stored.",
        "weeks": weeks,
        "rows": heatmap_rows,
        "reteach_topics": reteach_list,
    }
