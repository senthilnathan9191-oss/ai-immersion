from typing import Dict, List


def format_shap_reasons(
    student: Dict,
    shap_by_feature: Dict[str, float],
    predicted_tier: str,
) -> List[Dict]:
    """
    Translate SHAP feature contributions and academic metrics into plain-English reasons.
    Uses supportive, non-judgmental language only.
    """
    candidates = []

    att_w4 = float(student["att_w4"])
    att_w8 = float(student["att_w8"])
    att_recent = (
        float(student["att_w5"])
        + float(student["att_w6"])
        + float(student["att_w7"])
        + float(student["att_w8"])
    ) / 4.0
    att_drop = att_w4 - att_w8

    # 1. Attendance signal
    att_shap = (
        shap_by_feature.get("att_drop_4w", 0.0)
        + shap_by_feature.get("att_recent", 0.0)
        + shap_by_feature.get("att_overall", 0.0)
    )
    if att_drop >= 5.0:
        candidates.append(
            {
                "key": "attendance_drop",
                "impact": round(float(att_shap), 4),
                "text": f"Attendance fell from {int(round(att_w4))}% to {int(round(att_w8))}% in 4 weeks.",
            }
        )
    elif att_recent < 78.0:
        candidates.append(
            {
                "key": "attendance_low",
                "impact": round(float(att_shap), 4),
                "text": f"Recent 4-week attendance averaged {int(round(att_recent))}%.",
            }
        )

    # 2. Submissions signal
    missed = int(student["missed_submissions"])
    late = int(student["late_submissions"])
    sub_shap = shap_by_feature.get("missed_submissions", 0.0) + shap_by_feature.get("late_submissions", 0.0)
    if missed > 0:
        noun = "submission" if missed == 1 else "submissions"
        candidates.append(
            {
                "key": "missed_submissions",
                "impact": round(float(sub_shap), 4),
                "text": f"{missed} {noun} missed.",
            }
        )
    elif late >= 2:
        candidates.append(
            {
                "key": "late_submissions",
                "impact": round(float(sub_shap), 4),
                "text": f"{late} submissions turned in late.",
            }
        )

    # 3. Internal marks signal
    t1 = float(student["test1_marks"])
    t2 = float(student["test2_marks"])
    t3 = float(student["test3_marks"])
    drop_t1_t2 = t1 - t2
    drop_t2_t3 = t2 - t3
    marks_shap = (
        shap_by_feature.get("marks_drop_t1_t2", 0.0)
        + shap_by_feature.get("marks_drop_t2_t3", 0.0)
        + shap_by_feature.get("test2_marks", 0.0)
        + shap_by_feature.get("test3_marks", 0.0)
    )
    if drop_t1_t2 >= 5.0:
        candidates.append(
            {
                "key": "marks_drop_t2",
                "impact": round(float(marks_shap), 4),
                "text": f"Internal 2 marks dropped by {int(round(drop_t1_t2))}.",
            }
        )
    elif drop_t2_t3 >= 5.0:
        candidates.append(
            {
                "key": "marks_drop_t3",
                "impact": round(float(marks_shap), 4),
                "text": f"Internal 3 marks dipped by {int(round(drop_t2_t3))}.",
            }
        )
    elif t3 < 60.0:
        candidates.append(
            {
                "key": "marks_low_t3",
                "impact": round(float(marks_shap), 4),
                "text": f"Internal 3 score is {int(round(t3))}/100.",
            }
        )

    # 4. Previous arrears signal
    arrears = int(student["previous_arrears"])
    arr_shap = shap_by_feature.get("previous_arrears", 0.0)
    if arrears > 0:
        noun = "arrear" if arrears == 1 else "arrears"
        candidates.append(
            {
                "key": "previous_arrears",
                "impact": round(float(arr_shap), 4),
                "text": f"{arrears} previous {noun} on record.",
            }
        )

    # Order primarily by SHAP contribution toward "Needs Support"
    candidates.sort(key=lambda item: item["impact"], reverse=True)

    if not candidates or predicted_tier == "Low":
        positive_summary = (
            f"Steady recent attendance ({int(round(att_recent))}%), consistent internal marks "
            f"(latest {int(round(t3))}/100), and regular submissions."
        )
        if predicted_tier == "Low":
            return [{"key": "steady", "impact": 0.0, "text": positive_summary}]

    return candidates[:4]
