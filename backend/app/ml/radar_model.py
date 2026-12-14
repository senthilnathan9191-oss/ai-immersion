import json
from typing import Dict, List, Tuple
import numpy as np
import shap
from sklearn.ensemble import RandomForestClassifier
from app.database import db_session
from app.ml.reason_formatter import format_shap_reasons

# Strictly academic features only. Never include demographics or chat activity.
FEATURE_NAMES: List[str] = [
    "att_recent",
    "att_drop_4w",
    "att_overall",
    "test1_marks",
    "test2_marks",
    "test3_marks",
    "marks_drop_t1_t2",
    "marks_drop_t2_t3",
    "missed_submissions",
    "late_submissions",
    "previous_arrears",
]

TIER_LABELS = {
    "Low": "Steady / Low Priority",
    "Medium": "Check In Soon",
    "Needs Support": "May Need Support",
}

TIER_ORDER = {"Needs Support": 0, "Medium": 1, "Low": 2}


def extract_features(row: Dict) -> List[float]:
    atts = [float(row[f"att_w{i}"]) for i in range(1, 9)]
    att_recent = sum(atts[4:]) / 4.0
    att_drop_4w = float(row["att_w4"]) - float(row["att_w8"])
    att_overall = sum(atts) / 8.0
    t1 = float(row["test1_marks"])
    t2 = float(row["test2_marks"])
    t3 = float(row["test3_marks"])
    return [
        att_recent,
        att_drop_4w,
        att_overall,
        t1,
        t2,
        t3,
        t1 - t2,
        t2 - t3,
        float(row["missed_submissions"]),
        float(row["late_submissions"]),
        float(row["previous_arrears"]),
    ]


def _derive_training_label(row: Dict) -> str:
    """Rule-informed ground truth for training the Random Forest on academic indicators."""
    atts = [float(row[f"att_w{i}"]) for i in range(1, 9)]
    att_recent = sum(atts[4:]) / 4.0
    att_drop = float(row["att_w4"]) - float(row["att_w8"])
    t1 = float(row["test1_marks"])
    t2 = float(row["test2_marks"])
    t3 = float(row["test3_marks"])
    missed = int(row["missed_submissions"])
    arrears = int(row["previous_arrears"])

    support_points = 0
    if att_recent < 75 or att_drop >= 14:
        support_points += 2
    elif att_recent < 82 or att_drop >= 7:
        support_points += 1

    if (t1 - t2) >= 10 or (t2 - t3) >= 10 or t3 < 55:
        support_points += 2
    elif (t1 - t2) >= 5 or t3 < 65:
        support_points += 1

    if missed >= 2:
        support_points += 2
    elif missed == 1:
        support_points += 1

    if arrears >= 2:
        support_points += 2
    elif arrears == 1:
        support_points += 1

    if support_points >= 5:
        return "Needs Support"
    if support_points >= 2:
        return "Medium"
    return "Low"


def train_and_score_students() -> Tuple[RandomForestClassifier, Dict]:
    """Train Random Forest on the 150-student academic dataset and store predictions + SHAP reasons."""
    with db_session() as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM students ORDER BY id").fetchall()]

    if not rows:
        raise RuntimeError("No student rows available to train Radar model")

    X = np.array([extract_features(r) for r in rows], dtype=float)
    y = np.array([_derive_training_label(r) for r in rows])

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=6,
        random_state=42,
        class_weight="balanced",
    )
    model.fit(X, y)

    classes = list(model.classes_)
    needs_idx = classes.index("Needs Support") if "Needs Support" in classes else 0
    medium_idx = classes.index("Medium") if "Medium" in classes else 0

    probs = model.predict_proba(X)
    preds = model.predict(X)

    explainer = shap.TreeExplainer(model)
    raw_shap = explainer.shap_values(X)
    if isinstance(raw_shap, list):
        shap_matrix = np.asarray(raw_shap[needs_idx], dtype=float)
    else:
        arr = np.asarray(raw_shap, dtype=float)
        shap_matrix = arr[:, :, needs_idx] if arr.ndim == 3 else arr

    tier_counts = {"Needs Support": 0, "Medium": 0, "Low": 0}
    with db_session() as conn:
        for idx, student in enumerate(rows):
            tier = str(preds[idx])
            tier_counts[tier] = tier_counts.get(tier, 0) + 1
            priority_score = round(
                float(probs[idx][needs_idx]) * 100.0 + float(probs[idx][medium_idx]) * 35.0,
                1,
            )
            shap_dict = {
                FEATURE_NAMES[f_i]: float(shap_matrix[idx][f_i])
                for f_i in range(len(FEATURE_NAMES))
            }
            reasons = format_shap_reasons(student, shap_dict, tier)
            conn.execute(
                """
                UPDATE students
                SET predicted_tier = ?, priority_score = ?, shap_reasons_json = ?
                WHERE id = ?
                """,
                (tier, priority_score, json.dumps(reasons), student["id"]),
            )

    return model, {"total_students": len(rows), "tier_counts": tier_counts, "features": FEATURE_NAMES}
