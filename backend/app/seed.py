import random
from datetime import datetime, timedelta, timezone
from app.auth import hash_password
from app.database import db_session

MENTOR_PROFILES = [
    ("mentor1", "Prof. Kavitha Narayanan", "Computer Science"),
    ("mentor2", "Prof. Rajeshwari Sundar", "Computer Science"),
    ("mentor3", "Prof. Vigneshwaran K.", "Information Technology"),
    ("mentor4", "Prof. Deepika Balasubramanian", "Computer Science"),
    ("mentor5", "Prof. Arunachalam M.", "Artificial Intelligence & DS"),
    ("mentor6", "Prof. Nithya Selvaraj", "Computer Science"),
    ("mentor7", "Prof. Praveen Kumar R.", "Information Technology"),
    ("mentor8", "Prof. Mahalakshmi P.", "Artificial Intelligence & DS"),
    ("mentor9", "Prof. Karthikeyan V.", "Computer Science"),
    ("mentor10", "Prof. Revathi Natarajan", "Information Technology"),
]

FIRST_NAMES = [
    "Priya", "Karthik", "Divya", "Aravind", "Meenakshi", "Surya", "Ananya", "Harish",
    "Keerthana", "Sanjay", "Nandhini", "Vignesh", "Aishwarya", "Pranav", "Lavanya",
    "Dinesh", "Swathi", "Gokul", "Pavithra", "Naveen", "Roshini", "Bala", "Shalini",
    "Manoj", "Vaishnavi", "Sathish", "Janani", "Kishore", "Madhumitha", "Raghu",
]

LAST_INITIALS = [
    "Dharshini", "Subramanian", "Bharathi", "Kumar", "Sundaram", "Prakash", "Krishnan",
    "Ramesh", "Venkatesh", "Murugan", "Selvam", "Natarajan", "Rajendran", "Shanmugam",
    "Balaji", "Govind", "Perumal", "Palanisamy", "Muthu", "Chellappan",
]


def _clamp(val: float, low: float, high: float) -> float:
    return round(max(low, min(high, val)), 1)


def _generate_student_metrics(rng: random.Random, archetype: str) -> dict:
    """Generate realistic academic-only metrics (never demographic or chat data)."""
    if archetype == "Needs Support":
        start_att = rng.uniform(82, 94)
        drop = rng.uniform(18, 30)
        w1 = _clamp(start_att, 50, 99)
        w2 = _clamp(start_att - rng.uniform(0, 2), 50, 99)
        w3 = _clamp(start_att - rng.uniform(0, 3), 50, 99)
        w4 = _clamp(start_att - rng.uniform(1, 4), 50, 99)
        w5 = _clamp(w4 - drop * 0.25, 45, 95)
        w6 = _clamp(w4 - drop * 0.50, 42, 92)
        w7 = _clamp(w4 - drop * 0.78, 40, 88)
        w8 = _clamp(w4 - drop, 38, 74)

        t1 = _clamp(rng.uniform(65, 84), 35, 98)
        t2 = _clamp(t1 - rng.uniform(10, 22), 28, 90)
        t3 = _clamp(t2 - rng.uniform(2, 10), 25, 88)
        missed = rng.randint(2, 4)
        late = rng.randint(1, 3)
        arrears = rng.choices([0, 1, 2, 3], weights=[2, 4, 3, 2])[0]
        weeks_to_notice = round(rng.uniform(1.0, 2.5), 1)
    elif archetype == "Medium":
        base_att = rng.uniform(74, 84)
        w1 = _clamp(base_att + rng.uniform(1, 5), 60, 96)
        w2 = _clamp(base_att + rng.uniform(0, 4), 60, 96)
        w3 = _clamp(base_att + rng.uniform(-1, 3), 60, 95)
        w4 = _clamp(base_att, 60, 95)
        w5 = _clamp(w4 - rng.uniform(1, 4), 58, 92)
        w6 = _clamp(w5 - rng.uniform(1, 4), 58, 90)
        w7 = _clamp(w6 - rng.uniform(0, 3), 58, 88)
        w8 = _clamp(w7 - rng.uniform(0, 3), 58, 84)

        t1 = _clamp(rng.uniform(62, 78), 40, 95)
        t2 = _clamp(t1 - rng.uniform(3, 10), 38, 90)
        t3 = _clamp(t2 + rng.uniform(-4, 4), 38, 90)
        missed = rng.randint(1, 2)
        late = rng.randint(1, 3)
        arrears = rng.choices([0, 1, 2], weights=[5, 4, 1])[0]
        weeks_to_notice = round(rng.uniform(2.0, 3.8), 1)
    else:
        base_att = rng.uniform(84, 96)
        w1, w2, w3, w4, w5, w6, w7, w8 = [
            _clamp(base_att + rng.uniform(-3, 3), 76, 99) for _ in range(8)
        ]
        t1 = _clamp(rng.uniform(74, 94), 65, 99)
        t2 = _clamp(t1 + rng.uniform(-4, 5), 65, 99)
        t3 = _clamp(t2 + rng.uniform(-3, 6), 65, 99)
        missed = 0
        late = rng.choices([0, 1], weights=[7, 3])[0]
        arrears = 0
        weeks_to_notice = round(rng.uniform(1.0, 2.0), 1)

    return {
        "att_w1": w1, "att_w2": w2, "att_w3": w3, "att_w4": w4,
        "att_w5": w5, "att_w6": w6, "att_w7": w7, "att_w8": w8,
        "test1_marks": t1, "test2_marks": t2, "test3_marks": t3,
        "missed_submissions": missed,
        "late_submissions": late,
        "previous_arrears": arrears,
        "weeks_to_notice": weeks_to_notice,
    }


def seed_database(force: bool = False) -> None:
    """Seed 10 mentors, 150 students, faculty & student demo accounts, and demo chart data."""
    with db_session() as conn:
        existing_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        if existing_students >= 150 and not force:
            return

        if force:
            conn.executescript(
                """
                DELETE FROM mentor_actions;
                DELETE FROM students;
                DELETE FROM semester_arrears_demo;
                DELETE FROM users;
                """
            )

        demo_pw_hash = hash_password("demo123")

        # 1. Create Faculty demo user
        conn.execute(
            """
            INSERT OR IGNORE INTO users (username, password_hash, full_name, role, department, privacy_acknowledged)
            VALUES (?, ?, ?, 'faculty', ?, 1)
            """,
            ("faculty1", demo_pw_hash, "Dr. Senthil Murugan", "Computer Science"),
        )

        # 2. Create 10 Mentors
        mentor_ids = []
        for username, full_name, dept in MENTOR_PROFILES:
            conn.execute(
                """
                INSERT OR IGNORE INTO users (username, password_hash, full_name, role, department, privacy_acknowledged)
                VALUES (?, ?, ?, 'mentor', ?, 1)
                """,
                (username, demo_pw_hash, full_name, dept),
            )
            mid = conn.execute(
                "SELECT id FROM users WHERE username = ?", (username,)
            ).fetchone()["id"]
            mentor_ids.append(mid)

        # 3. Create Demo Student Logins (privacy_acknowledged = 0 so first-login screen appears)
        conn.execute(
            """
            INSERT OR IGNORE INTO users (username, password_hash, full_name, role, department, privacy_acknowledged)
            VALUES (?, ?, ?, 'student', ?, 0)
            """,
            ("student1", demo_pw_hash, "Priya Dharshini", "Computer Science"),
        )
        student1_uid = conn.execute(
            "SELECT id FROM users WHERE username = 'student1'"
        ).fetchone()["id"]

        conn.execute(
            """
            INSERT OR IGNORE INTO users (username, password_hash, full_name, role, department, privacy_acknowledged)
            VALUES (?, ?, ?, 'student', ?, 0)
            """,
            ("student2", demo_pw_hash, "Aravind Kumar", "Computer Science"),
        )
        student2_uid = conn.execute(
            "SELECT id FROM users WHERE username = 'student2'"
        ).fetchone()["id"]

        # 4. Generate 150 students (15 per mentor)
        rng = random.Random(42)
        archetype_pattern = (
            ["Needs Support"] * 4
            + ["Medium"] * 4
            + ["Low"] * 7
        )

        student_idx = 0
        for m_idx, mentor_id in enumerate(mentor_ids):
            pattern = archetype_pattern.copy()
            if m_idx > 0:
                rng.shuffle(pattern)

            for slot in range(15):
                student_idx += 1
                roll_no = f"23CS{student_idx:03d}"
                semester = 4 if student_idx <= 80 else 6

                # Special handcrafted showcase students for clean demo storytelling
                if student_idx == 1:
                    name = "Priya Dharshini"
                    uid = student1_uid
                    metrics = {
                        "att_w1": 92.0, "att_w2": 91.0, "att_w3": 90.0, "att_w4": 90.0,
                        "att_w5": 82.0, "att_w6": 74.0, "att_w7": 68.0, "att_w8": 62.0,
                        "test1_marks": 78.0, "test2_marks": 63.0, "test3_marks": 58.0,
                        "missed_submissions": 2, "late_submissions": 1, "previous_arrears": 0,
                        "weeks_to_notice": 1.5,
                    }
                    archetype = "Needs Support"
                elif student_idx == 2:
                    name = "Karthik Subramanian"
                    uid = None
                    metrics = {
                        "att_w1": 85.0, "att_w2": 84.0, "att_w3": 80.0, "att_w4": 76.0,
                        "att_w5": 72.0, "att_w6": 68.0, "att_w7": 64.0, "att_w8": 59.0,
                        "test1_marks": 66.0, "test2_marks": 54.0, "test3_marks": 49.0,
                        "missed_submissions": 3, "late_submissions": 2, "previous_arrears": 2,
                        "weeks_to_notice": 2.0,
                    }
                    archetype = "Needs Support"
                elif student_idx == 16:
                    name = "Aravind Kumar"
                    uid = student2_uid
                    archetype = pattern[slot]
                    metrics = _generate_student_metrics(rng, archetype)
                else:
                    fn = FIRST_NAMES[(student_idx * 7 + m_idx) % len(FIRST_NAMES)]
                    ln = LAST_INITIALS[(student_idx * 11 + slot) % len(LAST_INITIALS)]
                    name = f"{fn} {ln}"
                    uid = None
                    archetype = pattern[slot]
                    metrics = _generate_student_metrics(rng, archetype)

                conn.execute(
                    """
                    INSERT INTO students (
                        user_id, roll_no, name, semester, mentor_id,
                        att_w1, att_w2, att_w3, att_w4, att_w5, att_w6, att_w7, att_w8,
                        test1_marks, test2_marks, test3_marks,
                        missed_submissions, late_submissions, previous_arrears,
                        predicted_tier, priority_score, weeks_to_notice
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        uid,
                        roll_no,
                        name,
                        semester,
                        mentor_id,
                        metrics["att_w1"], metrics["att_w2"], metrics["att_w3"], metrics["att_w4"],
                        metrics["att_w5"], metrics["att_w6"], metrics["att_w7"], metrics["att_w8"],
                        metrics["test1_marks"], metrics["test2_marks"], metrics["test3_marks"],
                        metrics["missed_submissions"], metrics["late_submissions"], metrics["previous_arrears"],
                        archetype,
                        0.0,
                        metrics["weeks_to_notice"],
                    ),
                )

        # 5. Seed a couple of sample mentor actions on mentor1's students
        now = datetime.now(timezone.utc)
        karthik = conn.execute(
            "SELECT id, mentor_id FROM students WHERE roll_no = '23CS002'"
        ).fetchone()
        if karthik:
            conn.execute(
                """
                INSERT INTO mentor_actions (student_id, mentor_id, action_text, outcome, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    karthik["id"],
                    karthik["mentor_id"],
                    "Spoke with Karthik after lab; arranged peer study buddy and extra DBMS practice.",
                    "Improving",
                    (now - timedelta(days=5)).isoformat(),
                    (now - timedelta(days=1)).isoformat(),
                ),
            )

        # 6. Seed demo institutional chart data: arrears per semester
        demo_semesters = [
            ("Sem 1", 1.8, 1.1),
            ("Sem 2", 2.1, 1.2),
            ("Sem 3", 2.4, 1.0),
            ("Sem 4", 2.0, 0.8),
            ("Sem 5", 1.7, 0.6),
            ("Sem 6", 1.4, 0.4),
        ]
        for sem, base_arr, sup_arr in demo_semesters:
            conn.execute(
                """
                INSERT INTO semester_arrears_demo (semester, avg_arrears_baseline, avg_arrears_with_early_support)
                VALUES (?, ?, ?)
                """,
                (sem, base_arr, sup_arr),
            )
