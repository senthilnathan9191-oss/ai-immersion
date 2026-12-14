import json
from typing import Dict, List
from app.database import db_session
from app.llm_client import active_llm_mode, generate_text
from app.ml.radar_model import TIER_ORDER


def _mentor_students_context(mentor_id: int) -> List[Dict]:
    with db_session() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, roll_no, name, semester, att_w4, att_w8,
                       test1_marks, test2_marks, test3_marks,
                       missed_submissions, late_submissions, previous_arrears,
                       predicted_tier, priority_score, shap_reasons_json
                FROM students
                WHERE mentor_id = ?
                """,
                (mentor_id,),
            ).fetchall()
        ]
    for r in rows:
        r["reasons"] = [item["text"] for item in json.loads(r["shap_reasons_json"] or "[]")]
    rows.sort(key=lambda x: (TIER_ORDER.get(x["predicted_tier"], 9), -x["priority_score"]))
    return rows


def _mock_mentor_reply(question: str, mentor_name: str, students: List[Dict]) -> str:
    q = question.lower()
    needs = [s for s in students if s["predicted_tier"] == "Needs Support"]
    medium = [s for s in students if s["predicted_tier"] == "Medium"]

    # Check if question mentions any assigned student by first or full name or roll_no
    matched_student = None
    for s in students:
        first = s["name"].split()[0].lower()
        if first in q or s["name"].lower() in q or s["roll_no"].lower() in q:
            matched_student = s
            break

    wants_message = any(k in q for k in ["draft", "message", "whatsapp", "email", "write to", "send"])

    if wants_message:
        target = matched_student or (needs[0] if needs else students[0])
        first = target["name"].split()[0]
        return (
            f"Here is a gentle, supportive message you can send to **{target['name']}**:\n\n"
            f"\"Hi {first}, hope you are doing well! I noticed things have been a bit busy lately and wanted to check in "
            f"with you. Let's catch up for a quick 10-minute chat this week after class so we can plan your upcoming "
            f"internals and submissions together. No pressure at all — I'm here to support you. — {mentor_name}\""
        )

    if matched_student:
        reasons_txt = " ".join(matched_student["reasons"]) or "Steady academic indicators."
        return (
            f"**{matched_student['name']} ({matched_student['roll_no']})** is currently marked as "
            f"**{'May Need Support' if matched_student['predicted_tier'] == 'Needs Support' else matched_student['predicted_tier']}**.\n\n"
            f"• Key reasons: {reasons_txt}\n"
            f"• Recent attendance: {matched_student['att_w8']:.0f}% (was {matched_student['att_w4']:.0f}% 4 weeks ago)\n"
            f"• Internal marks: Test 1: {matched_student['test1_marks']:.0f}, Test 2: {matched_student['test2_marks']:.0f}, Test 3: {matched_student['test3_marks']:.0f}\n"
            f"• Missed/late submissions: {matched_student['missed_submissions']} missed, {matched_student['late_submissions']} late\n\n"
            "Note: This flag means it is worth a supportive conversation, not a verdict. "
            "Ask if you'd like me to draft a gentle check-in message."
        )

    lines = [f"Among your **{len(students)}** assigned mentees, here is this week's priority summary:"]
    if needs:
        lines.append("\n**May Need Support (priority check-in):**")
        for s in needs[:5]:
            reason = s["reasons"][0] if s["reasons"] else "Recent dip in academic metrics."
            lines.append(f"• **{s['name']} ({s['roll_no']})**: {reason}")
    if medium:
        lines.append("\n**Check In Soon (early watch):**")
        for s in medium[:3]:
            reason = s["reasons"][0] if s["reasons"] else "Minor dip observed."
            lines.append(f"• **{s['name']} ({s['roll_no']})**: {reason}")

    lines.append("\nRemember: flags mean 'worth a conversation', not a verdict. You can ask \"Why was Priya flagged?\" or \"Draft a gentle message for Priya\".")
    return "\n".join(lines)


def run_mentor_assistant(mentor: Dict, question: str) -> Dict:
    students = _mentor_students_context(mentor["id"])
    summary_rows = [
        {
            "roll_no": s["roll_no"],
            "name": s["name"],
            "tier": "May Need Support" if s["predicted_tier"] == "Needs Support" else s["predicted_tier"],
            "att_4w_ago": s["att_w4"],
            "att_latest": s["att_w8"],
            "test1": s["test1_marks"],
            "test2": s["test2_marks"],
            "test3": s["test3_marks"],
            "missed_submissions": s["missed_submissions"],
            "late_submissions": s["late_submissions"],
            "previous_arrears": s["previous_arrears"],
            "shap_reasons": s["reasons"],
        }
        for s in students
    ]

    system_prompt = (
        "You are the NalVazhi Mentor Assistant at Rathinam College. "
        "You have access ONLY to this mentor's assigned students' attendance, internal marks, submissions, and SHAP reasons. "
        "Never use harsh labels like 'high risk' or 'weak student' — use 'May Need Support'. "
        "Remind mentors that flags mean 'worth a conversation', not a verdict. "
        "If asked about a student not in the list below, state that you can only view this mentor's assigned students."
    )
    user_prompt = (
        f"Mentor: {mentor['full_name']}\n"
        f"Assigned Students Data:\n{json.dumps(summary_rows, indent=2)}\n\n"
        f"Mentor Question: {question}"
    )

    llm_reply = generate_text(system_prompt, user_prompt)
    answer = llm_reply if llm_reply else _mock_mentor_reply(question, mentor["full_name"], students)
    return {"answer": answer, "llm_mode": active_llm_mode(), "student_scope_count": len(students)}


def _faculty_heatmap_context() -> List[Dict]:
    with db_session() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT subject, topic, week_label, COUNT(*) AS doubt_count
                FROM anonymous_confusion_logs
                GROUP BY subject, topic, week_label
                ORDER BY doubt_count DESC
                """
            ).fetchall()
        ]
    return rows


def _mock_faculty_reply(question: str, rows: List[Dict]) -> str:
    if not rows:
        return "No anonymous student doubt trends have been logged yet. Once students ask doubts in NalVazhi Guru, topic counts will appear here."

    totals: Dict[tuple, int] = {}
    for r in rows:
        key = (r["subject"], r["topic"])
        totals[key] = totals.get(key, 0) + r["doubt_count"]
    ranked = sorted(totals.items(), key=lambda x: x[1], reverse=True)

    lines = ["Based on the anonymous weekly **Confusion Heatmap** (no student identities or raw questions are stored):"]
    lines.append("\n**Top Topics to Re-teach:**")
    for (subj, topic), total in ranked[:4]:
        lines.append(f"• **{topic}** ({subj}) — {total} anonymous student doubts logged")

    top_subj, top_topic = ranked[0][0]
    lines.append("\n**Suggested Re-teaching Plan:**")
    lines.append(
        f"1. Start the next **{top_subj}** lecture with a 10-minute whiteboard walkthrough of **{top_topic}** using one step-by-step worked example from your uploaded slide."
    )
    lines.append(
        "2. Pause halfway and give a quick 2-minute peer check / poll to verify where students get stuck before moving to the next topic."
    )
    lines.append(
        "3. Highlight the exact slide/page number in class so students can revise with NalVazhi Guru after hours."
    )
    return "\n".join(lines)


def run_faculty_assistant(faculty: Dict, question: str) -> Dict:
    rows = _faculty_heatmap_context()
    system_prompt = (
        "You are the NalVazhi Faculty Assistant at Rathinam College. "
        "You ONLY receive anonymous topic-level confusion counts per subject and week. "
        "Never claim to know any student's name or exact chat question. "
        "Explain the confusion heatmap trends clearly and suggest practical ways to re-teach the top confused topics."
    )
    user_prompt = (
        f"Faculty: {faculty['full_name']}\n"
        f"Anonymous Weekly Confusion Data:\n{json.dumps(rows, indent=2)}\n\n"
        f"Faculty Question: {question}"
    )
    llm_reply = generate_text(system_prompt, user_prompt)
    answer = llm_reply if llm_reply else _mock_faculty_reply(question, rows)
    return {"answer": answer, "llm_mode": active_llm_mode()}
