import os
import sqlite3
from typing import Optional, Any
from datetime import datetime

DB_NAME = "patients.db"

PATIENTS_SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS patients (
    reg_no     INTEGER PRIMARY KEY AUTOINCREMENT,  -- Registration Number
    name       TEXT NOT NULL,
    age        INTEGER CHECK(age >= 0 AND age <= 130),
    sex        TEXT CHECK(sex IN ('Male','Female','Other')) NOT NULL,
    phone      TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_patients_name  ON patients(name);
CREATE INDEX IF NOT EXISTS idx_patients_phone ON patients(phone);
"""

class PatientsDB:
    def __init__(self, db_path: str = DB_NAME):
        self.db_path = db_path
        self.con: Optional[sqlite3.Connection] = None

    def connect(self) -> None:
        existed = os.path.exists(self.db_path)

        self.con = sqlite3.connect(self.db_path)
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA foreign_keys = ON;")

        self.con.executescript(PATIENTS_SCHEMA)
        self.con.commit()

        print(f"[PatientsDB] {'Loaded' if existed else 'Created'}: {self.db_path}")

    def close(self) -> None:
        if self.con:
            self.con.commit()
            self.con.close()
            self.con = None

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        if not self.con:
            raise RuntimeError("DB not connected. Call connect() first.")
        return self.con.execute(sql, params)

    def commit(self) -> None:
        if self.con:
            self.con.commit()

    # -----------------------------
    # CRUD Operations
    # -----------------------------

    def add_patient(self, name: str, age: int, sex: str, phone: str = "") -> int:
        if sex not in ("Male", "Female", "Other"):
            raise ValueError("sex must be: Male/Female/Other")

        cur = self.execute(
            """
            INSERT INTO patients(name, age, sex, phone)
            VALUES (?, ?, ?, ?)
            """,
            (name.strip(), age, sex, phone.strip()),
        )
        self.commit()
        return int(cur.lastrowid)  # reg_no

    def get_patient(self, reg_no: int) -> Optional[dict[str, Any]]:
        cur = self.execute(
            """
            SELECT reg_no, name, age, sex, phone, created_at
            FROM patients
            WHERE reg_no = ?
            """,
            (reg_no,),
        )
        row = cur.fetchone()
        return dict(row) if row else None

    def search_patients(self, query: str, limit: int = 30) -> list[dict[str, Any]]:
        q = f"%{query.strip()}%"
        cur = self.execute(
            """
            SELECT reg_no, name, age, sex, phone, created_at
            FROM patients
            WHERE name LIKE ? OR phone LIKE ? OR CAST(reg_no AS TEXT) LIKE ?
            ORDER BY reg_no DESC
            LIMIT ?
            """,
            (q, q, q, limit),
        )
        return [dict(r) for r in cur.fetchall()]

    def update_patient(self, reg_no: int, name: str, age: int, sex: str, phone: str = "") -> None:
        if sex not in ("Male", "Female", "Other"):
            raise ValueError("sex must be: Male/Female/Other")

        self.execute(
            """
            UPDATE patients
            SET name = ?, age = ?, sex = ?, phone = ?
            WHERE reg_no = ?
            """,
            (name.strip(), age, sex, phone.strip(), reg_no),
        )
        self.commit()

    def delete_patient(self, reg_no: int) -> None:
        self.execute("DELETE FROM patients WHERE reg_no = ?", (reg_no,))
        self.commit()

SEP = "###"   # list separator


INTERACTIONS_SCHEMA = f"""
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS interactions (
    interaction_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id            INTEGER NOT NULL,

    causes                TEXT DEFAULT '',
    clinical_examination  TEXT DEFAULT '',
    clinical_presentation TEXT DEFAULT '',
    lab_investigation     TEXT DEFAULT '',
    diseases              TEXT DEFAULT '',

    interaction_time      TEXT DEFAULT (datetime('now')),

    FOREIGN KEY(patient_id) REFERENCES patients(reg_no)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_interactions_patient ON interactions(patient_id);
CREATE INDEX IF NOT EXISTS idx_interactions_time ON interactions(interaction_time);
"""


def _pack_list(items: list[str]) -> str:
    """['a','b'] -> 'a###b'"""
    items = [x.strip() for x in items if x and x.strip()]
    return SEP.join(items)

def _unpack_list(s: str) -> list[str]:
    """'a###b' -> ['a','b']"""
    s = s or ""
    if not s.strip():
        return []
    return [x for x in (part.strip() for part in s.split(SEP)) if x]


class InteractionsDB:
    def __init__(self, db_path: str = DB_NAME):
        self.db_path = db_path
        self.con: Optional[sqlite3.Connection] = None

    def connect(self) -> None:
        """Connect to patients.db and ensure table exists."""
        self.con = sqlite3.connect(self.db_path)
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA foreign_keys = ON;")
        self.con.executescript(INTERACTIONS_SCHEMA)
        self.con.commit()

    def close(self) -> None:
        if self.con:
            self.con.commit()
            self.con.close()
            self.con = None

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        if not self.con:
            raise RuntimeError("DB not connected. Call connect() first.")
        return self.con.execute(sql, params)

    # -------------------------
    # CRUD
    # -------------------------
    def add_interaction(
        self,
        patient_id: int,
        causes: list[str],
        clinical_examination: list[str],
        clinical_presentation: list[str],
        lab_investigation: list[str],
        diseases: list[str],
        interaction_time: Optional[str] = None  # 'YYYY-MM-DD HH:MM:SS'
    ) -> int:
        """
        Stores list fields as SEP-joined strings.
        FK enforced: patient_id must exist in patients(reg_no).
        """
        if interaction_time is None:
            interaction_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cur = self.execute(
            """
            INSERT INTO interactions(
                patient_id, causes, clinical_examination, clinical_presentation,
                lab_investigation, diseases, interaction_time
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                patient_id,
                _pack_list(causes),
                _pack_list(clinical_examination),
                _pack_list(clinical_presentation),
                _pack_list(lab_investigation),
                _pack_list(diseases),
                interaction_time,
            ),
        )
        self.con.commit()
        return int(cur.lastrowid)

    def get_interactions(self, patient_id: int) -> list[dict[str, Any]]:
        cur = self.execute(
            """
            SELECT *
            FROM interactions
            WHERE patient_id = ?
            ORDER BY interaction_time DESC
            """,
            (patient_id,),
        )
        out = []
        for r in cur.fetchall():
            d = dict(r)
            # unpack list fields back into python lists
            d["causes"] = _unpack_list(d["causes"])
            d["clinical_examination"] = _unpack_list(d["clinical_examination"])
            d["clinical_presentation"] = _unpack_list(d["clinical_presentation"])
            d["lab_investigation"] = _unpack_list(d["lab_investigation"])
            d["diseases"] = _unpack_list(d["diseases"])
            out.append(d)
        return out

    def delete_interaction(self, interaction_id: int) -> None:
        self.execute("DELETE FROM interactions WHERE interaction_id = ?", (interaction_id,))
        self.con.commit()

    def get_consultation_history(self, limit: int = 200) -> list[dict[str, Any]]:
        cur = self.execute(
            """
            SELECT
                i.interaction_id,
                i.patient_id,
                p.name,
                p.age,
                p.sex,
                p.phone,
                i.clinical_presentation,
                i.diseases,
                i.interaction_time
            FROM interactions i
            JOIN patients p ON p.reg_no = i.patient_id
            ORDER BY i.interaction_time DESC
            LIMIT ?
            """,
            (limit,),
        )
        rows = []
        for r in cur.fetchall():
            row = dict(r)
            row["clinical_presentation"] = _unpack_list(row["clinical_presentation"])
            row["diseases"] = _unpack_list(row["diseases"])
            rows.append(row)
        return rows

    def search_consultations(self, search_type: str, search_term: str, limit: int = 200) -> list[dict[str, Any]]:
        q = f"%{search_term.strip()}%"
        filters = {
            "Patient Name": "p.name LIKE ?",
            "Patient ID": "CAST(i.patient_id AS TEXT) LIKE ?",
            "Symptom": "i.clinical_presentation LIKE ?",
            "Diagnosis": "i.diseases LIKE ?",
            "Date": "i.interaction_time LIKE ?",
        }
        where_clause = filters.get(search_type, "p.name LIKE ?")
        cur = self.execute(
            f"""
            SELECT
                i.interaction_id,
                i.patient_id,
                p.name,
                p.age,
                p.sex,
                p.phone,
                i.causes,
                i.clinical_examination,
                i.clinical_presentation,
                i.lab_investigation,
                i.diseases,
                i.interaction_time
            FROM interactions i
            JOIN patients p ON p.reg_no = i.patient_id
            WHERE {where_clause}
            ORDER BY i.interaction_time DESC
            LIMIT ?
            """,
            (q, limit),
        )

        out = []
        for r in cur.fetchall():
            d = dict(r)
            d["causes"] = _unpack_list(d["causes"])
            d["clinical_examination"] = _unpack_list(d["clinical_examination"])
            d["clinical_presentation"] = _unpack_list(d["clinical_presentation"])
            d["lab_investigation"] = _unpack_list(d["lab_investigation"])
            d["diseases"] = _unpack_list(d["diseases"])
            out.append(d)
        return out
