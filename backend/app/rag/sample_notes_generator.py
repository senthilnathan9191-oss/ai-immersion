from datetime import datetime, timedelta, timezone
from pathlib import Path
from pptx import Presentation
from app.config import SAMPLE_NOTES_DIR
from app.database import db_session
from app.rag.parser import parse_note_file


def _create_ds_pptx(out_path: Path) -> None:
    prs = Presentation()
    slides_data = [
        (
            "Stack vs Queue Operations",
            [
                "Stack follows LIFO (Last In, First Out). Key operations: push(x), pop(), peek().",
                "Queue follows FIFO (First In, First Out). Key operations: enqueue(x), dequeue().",
                "Teacher Method: Trace pointer top for Stack (-1 initially) and front/rear for Queue.",
                "Example: Push 10, Push 20, Pop -> returns 20 because 20 entered last.",
            ],
        ),
        (
            "Binary Search Tree (BST) Insertion",
            [
                "BST Property: Left child < Root < Right child for every node.",
                "Teacher's 3-Step Insertion Method:",
                "Step 1: Compare new key K with current node.",
                "Step 2: If K < node, move left; if K > node, move right.",
                "Step 3: Insert K when an empty NULL link is reached.",
                "Important Exam Note: Inorder traversal (Left-Root-Right) always prints BST keys in sorted ascending order.",
            ],
        ),
        (
            "AVL Tree Rotations",
            [
                "An AVL tree is a height-balanced BST.",
                "Balance Factor (BF) = Height(Left Subtree) - Height(Right Subtree).",
                "Allowed BF values: -1, 0, +1. If |BF| > 1, rebalance using rotations.",
                "Four Cases taught in class:",
                "1. LL imbalance -> Single Right Rotation.",
                "2. RR imbalance -> Single Left Rotation.",
                "3. LR imbalance -> Left Rotation on child, then Right Rotation on root.",
                "4. RL imbalance -> Right Rotation on child, then Left Rotation on root.",
            ],
        ),
        (
            "Dijkstra Shortest Path Method",
            [
                "Finds shortest path from single source in graphs with non-negative edge weights.",
                "Teacher's Table Method: Initialize dist[source] = 0 and all others = infinity.",
                "At each step: pick unvisited vertex u with smallest dist[u], mark visited, and relax neighbors v.",
                "Relaxation Formula: if dist[u] + weight(u,v) < dist[v], update dist[v].",
            ],
        ),
        (
            "Hashing and Collision Resolution",
            [
                "Hash Function Method: h(k) = k mod TableSize.",
                "Collision occurs when two keys map to the same slot.",
                "Linear Probing: check (h(k) + i) mod TableSize for i = 0, 1, 2, ...",
                "Separate Chaining: store a linked list at each table slot.",
            ],
        ),
    ]
    layout = prs.slide_layouts[1]
    for title, bullets in slides_data:
        slide = prs.slides.add_slide(layout)
        slide.shapes.title.text = title
        tf = slide.placeholders[1].text_frame
        tf.clear()
        for idx, line in enumerate(bullets):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.text = line
    prs.save(str(out_path))


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _write_pdf_pages(out_path: Path, pages: list) -> None:
    """Write a clean multi-page PDF 1.4 file with Helvetica text (no external PDF-writer dependency)."""
    objects = []
    # Obj 1: Catalog, Obj 2: Pages, Obj 3: Font (Helvetica), Obj 4: FontBold
    num_pages = len(pages)
    page_ids = []
    content_ids = []
    next_id = 5
    for _ in range(num_pages):
        page_ids.append(next_id)
        content_ids.append(next_id + 1)
        next_id += 2

    objects.append((1, b"<< /Type /Catalog /Pages 2 0 R >>"))
    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects.append((2, f"<< /Type /Pages /Kids [ {kids_str} ] /Count {num_pages} >>".encode("ascii")))
    objects.append((3, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"))
    objects.append((4, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"))

    for idx, (heading, lines) in enumerate(pages):
        pid = page_ids[idx]
        cid = content_ids[idx]
        page_dict = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {cid} 0 R >>"
        ).encode("ascii")
        objects.append((pid, page_dict))

        stream_cmds = ["BT", f"/F2 15 Tf 54 720 Td ({_pdf_escape(heading)}) Tj", "/F1 11 Tf 0 -28 Td"]
        for line in lines:
            stream_cmds.append(f"({_pdf_escape(line)}) Tj 0 -20 Td")
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1", errors="replace")
        content_obj = (
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        objects.append((cid, content_obj))

    objects.sort(key=lambda x: x[0])
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0] * (len(objects) + 1)
    for obj_id, body in objects:
        offsets[obj_id] = len(out)
        out.extend(f"{obj_id} 0 obj\n".encode("ascii"))
        out.extend(body)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for obj_id in range(1, len(objects) + 1):
        out.extend(f"{offsets[obj_id]:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    out_path.write_bytes(bytes(out))


def _create_dbms_pdf(out_path: Path) -> None:
    pages = [
        (
            "Functional Dependencies & Attribute Closure",
            [
                "Topic: Functional Dependencies & Candidate Keys",
                "A functional dependency X -> Y means X uniquely determines Y.",
                "Teacher Method for Candidate Keys using Closure (X+):",
                "Step 1: Start with result = X.",
                "Step 2: For each FD A -> B, if A is a subset of result, add B to result.",
                "Step 3: Repeat until no new attributes can be added.",
                "If X+ contains all attributes of relation R, X is a superkey.",
            ],
        ),
        (
            "1NF, 2NF and 3NF Normalization",
            [
                "Topic: 1NF, 2NF, and 3NF Normalization",
                "1NF Rule: Every attribute must hold atomic (single) values; no repeating groups.",
                "2NF Rule: Must be in 1NF and have NO partial dependency (non-prime attribute depending on part of a composite key).",
                "3NF Rule: Must be in 2NF and have NO transitive dependency (non-prime -> non-prime).",
                "Class Decomposition Steps: Identify candidate key -> check partial deps -> split table -> check transitive deps.",
            ],
        ),
        (
            "BCNF & Lossless Join Decomposition",
            [
                "Topic: BCNF & Lossless Join",
                "BCNF Rule: For every non-trivial FD X -> Y, X must be a superkey.",
                "BCNF is stricter than 3NF and removes anomalies caused by overlapping candidate keys.",
                "Lossless Join Check: R1 intersect R2 must be a superkey of either R1 or R2.",
            ],
        ),
        (
            "ACID Properties & Two-Phase Locking",
            [
                "Topic: ACID Properties & Two-Phase Locking (2PL)",
                "ACID stands for Atomicity, Consistency, Isolation, Durability.",
                "Two-Phase Locking (2PL) Method for Serializability:",
                "1. Growing Phase: Transaction may acquire locks (Shared/Exclusive) but cannot release any lock.",
                "2. Shrinking Phase: Transaction may release locks but cannot acquire any new lock.",
            ],
        ),
    ]
    _write_pdf_pages(out_path, pages)


def _create_os_pdf(out_path: Path) -> None:
    pages = [
        (
            "CPU Scheduling: SJF and Round Robin",
            [
                "Topic: CPU Scheduling (SJF & Round Robin)",
                "Teacher's Gantt Chart Formula Method:",
                "Turnaround Time (TAT) = Completion Time - Arrival Time.",
                "Waiting Time (WT) = Turnaround Time - Burst Time.",
                "Round Robin uses a fixed Time Quantum (q). Ready queue is FIFO.",
                "SJF picks the arrived process with shortest burst time to minimize average waiting time.",
            ],
        ),
        (
            "Deadlocks & Banker's Algorithm",
            [
                "Topic: Deadlocks & Banker's Algorithm",
                "Four Coffman Conditions for Deadlock: Mutual Exclusion, Hold and Wait, No Preemption, Circular Wait.",
                "Banker's Safety Check Steps:",
                "Step 1: Compute Need[i] = Max[i] - Allocation[i].",
                "Step 2: Find process i with Need[i] <= Work; mark finished and set Work = Work + Allocation[i].",
                "If all processes finish, the system is in a Safe State.",
            ],
        ),
        (
            "Paging & Virtual Memory",
            [
                "Topic: Paging & Virtual Memory",
                "Logical address splits into Page Number (p) and Offset (d).",
                "Page Table maps Page Number (p) to Frame Number (f) in physical memory.",
                "Effective Access Time (EAT) = h * (TLB + Mem) + (1 - h) * (TLB + 2 * Mem), where h is TLB hit ratio.",
            ],
        ),
    ]
    _write_pdf_pages(out_path, pages)


def seed_sample_notes_and_heatmap() -> None:
    """Create and index 3 sample lecture files and seed anonymous weekly confusion counts."""
    SAMPLE_NOTES_DIR.mkdir(parents=True, exist_ok=True)
    with db_session() as conn:
        existing_notes = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
        if existing_notes > 0:
            return
        faculty = conn.execute(
            "SELECT id FROM users WHERE role = 'faculty' ORDER BY id LIMIT 1"
        ).fetchone()
        if not faculty:
            return
        faculty_id = faculty["id"]

    files_to_seed = [
        ("Data Structures", SAMPLE_NOTES_DIR / "Data_Structures_Trees_Graphs.pptx", "pptx", _create_ds_pptx),
        ("Database Management Systems", SAMPLE_NOTES_DIR / "DBMS_Normalization_Transactions.pdf", "pdf", _create_dbms_pdf),
        ("Operating Systems", SAMPLE_NOTES_DIR / "OS_Scheduling_Deadlocks.pdf", "pdf", _create_os_pdf),
    ]

    now = datetime.now(timezone.utc)
    with db_session() as conn:
        for subject, path, ftype, creator in files_to_seed:
            creator(path)
            chunks = parse_note_file(path)
            cur = conn.execute(
                """
                INSERT INTO notes (subject, filename, file_type, file_path, uploaded_by, total_pages_or_slides, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (subject, path.name, ftype, str(path), faculty_id, len(chunks), now.isoformat()),
            )
            note_id = cur.lastrowid
            for ch in chunks:
                conn.execute(
                    """
                    INSERT INTO note_chunks (note_id, subject, page_or_slide, topic, text, faiss_idx)
                    VALUES (?, ?, ?, ?, ?, NULL)
                    """,
                    (note_id, subject, ch["page_or_slide"], ch["topic"], ch["text"]),
                )

        # Seed anonymous weekly confusion logs (NO student IDs or questions ever stored)
        existing_logs = conn.execute("SELECT COUNT(*) FROM anonymous_confusion_logs").fetchone()[0]
        if existing_logs == 0:
            seed_counts = [
                ("Data Structures", "AVL Tree Rotations", "Week 1", 4),
                ("Data Structures", "AVL Tree Rotations", "Week 2", 9),
                ("Data Structures", "AVL Tree Rotations", "Week 3", 14),
                ("Data Structures", "AVL Tree Rotations", "Week 4", 18),
                ("Data Structures", "Binary Search Tree (BST) Insertion", "Week 1", 3),
                ("Data Structures", "Binary Search Tree (BST) Insertion", "Week 2", 6),
                ("Data Structures", "Binary Search Tree (BST) Insertion", "Week 3", 5),
                ("Data Structures", "Dijkstra Shortest Path Method", "Week 3", 8),
                ("Data Structures", "Dijkstra Shortest Path Method", "Week 4", 11),
                ("Database Management Systems", "1NF, 2NF, and 3NF Normalization", "Week 2", 7),
                ("Database Management Systems", "1NF, 2NF, and 3NF Normalization", "Week 3", 12),
                ("Database Management Systems", "1NF, 2NF, and 3NF Normalization", "Week 4", 15),
                ("Database Management Systems", "BCNF & Lossless Join", "Week 4", 10),
                ("Operating Systems", "Deadlocks & Banker's Algorithm", "Week 3", 9),
                ("Operating Systems", "Deadlocks & Banker's Algorithm", "Week 4", 13),
                ("Operating Systems", "CPU Scheduling (SJF & Round Robin)", "Week 2", 5),
            ]
            for subj, topic, week_label, count in seed_counts:
                for _ in range(count):
                    conn.execute(
                        """
                        INSERT INTO anonymous_confusion_logs (subject, topic, week_label, created_at)
                        VALUES (?, ?, ?, ?)
                        """,
                        (subj, topic, week_label, (now - timedelta(days=1)).isoformat()),
                    )
