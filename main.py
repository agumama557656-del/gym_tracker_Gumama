import pymysql
from collections import Counter
from contextlib import closing
from datetime import date, datetime, time
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

# --- MySQL connection settings (default XAMPP: root / empty password) ---
DB_CONFIG = {
    "host": "127.0.0.1",
    "user": "root",
    "password": "",
    "database": "gym_tracker",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit": True,
}

app = FastAPI(title="Gym Membership Attendance Tracker")


class Visit(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    member_name: str = Field(min_length=1, max_length=100)
    membership_type: Literal["Monthly", "Annual", "Walk-in"]
    visit_date: date
    check_in_time: time
    check_out_time: time
    fee_paid: float = Field(ge=0)


def run(sql, params=()):
    """Run one SQL statement. Returns (rows, new_id, rows_changed)."""
    with closing(pymysql.connect(**DB_CONFIG)) as con:
        with con.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
            return list(rows), cur.lastrowid, cur.rowcount


# Create table with VARCHAR / DATE / TIME / DECIMAL
run("""CREATE TABLE IF NOT EXISTS visits (
    id INT AUTO_INCREMENT PRIMARY KEY,
    member_name VARCHAR(100) NOT NULL,
    membership_type VARCHAR(50) NOT NULL,
    visit_date DATE NOT NULL,
    check_in_time TIME NOT NULL,
    check_out_time TIME NOT NULL,
    fee_paid DECIMAL(10,2) NOT NULL
)""")


def values(v: Visit):
    return (
        v.member_name,
        v.membership_type,
        v.visit_date.isoformat(),
        v.check_in_time.isoformat(timespec="minutes"),
        v.check_out_time.isoformat(timespec="minutes"),
        v.fee_paid,
    )


def format_row(row: dict):
    """Convert MySQL Date/Time/Decimal objects to JSON-friendly strings/numbers."""
    return {
        "id": row["id"],
        "member_name": row["member_name"],
        "membership_type": row["membership_type"],
        "visit_date": str(row["visit_date"]),
        "check_in_time": str(row["check_in_time"]),
        "check_out_time": str(row["check_out_time"]),
        "fee_paid": float(row["fee_paid"]),
    }


def find(visit_id: int):
    rows, _, _ = run("SELECT * FROM visits WHERE id = %s", (visit_id,))
    if not rows:
        raise HTTPException(404, "Record not found")
    return format_row(rows[0])


# Create
@app.post("/visits", status_code=201)
def create_visit(v: Visit):
    _, new_id, _ = run(
        "INSERT INTO visits (member_name, membership_type, visit_date, "
        "check_in_time, check_out_time, fee_paid) VALUES (%s, %s, %s, %s, %s, %s)",
        values(v),
    )
    return find(new_id)


# Read all
@app.get("/visits")
def list_visits():
    rows, _, _ = run("SELECT * FROM visits ORDER BY id")
    return [format_row(r) for r in rows]


# Read one
@app.get("/visits/{visit_id}")
def get_visit(visit_id: int):
    return find(visit_id)


# Update
@app.put("/visits/{visit_id}")
def update_visit(visit_id: int, v: Visit):
    find(visit_id)
    run(
        "UPDATE visits SET member_name = %s, membership_type = %s, "
        "visit_date = %s, check_in_time = %s, check_out_time = %s, "
        "fee_paid = %s WHERE id = %s",
        (*values(v), visit_id),
    )
    return find(visit_id)


# Delete
@app.delete("/visits/{visit_id}")
def delete_visit(visit_id: int):
    find(visit_id)
    run("DELETE FROM visits WHERE id = %s", (visit_id,))
    return {"message": "Record deleted"}


# Report: Python does the calculations
@app.get("/reports/attendance-summary")
def attendance_summary():
    records = list_visits()

    durations = []
    for r in records:
        in_dt = datetime.fromisoformat(f"{r['visit_date']}T{r['check_in_time']}")
        out_dt = datetime.fromisoformat(f"{r['visit_date']}T{r['check_out_time']}")
        durations.append((out_dt - in_dt).total_seconds() / 60)

    day_counts = Counter(
        date.fromisoformat(r["visit_date"]).strftime("%A") for r in records
    )
    member_counts = Counter(r["member_name"] for r in records)

    revenue_by_type = {}
    for r in records:
        t = r["membership_type"]
        revenue_by_type[t] = round(revenue_by_type.get(t, 0.0) + r["fee_paid"], 2)

    return {
        "total_visits": len(records),
        "total_revenue": round(sum(r["fee_paid"] for r in records), 2),
        "average_visit_minutes": (
            round(sum(durations) / len(durations), 2) if durations else 0
        ),
        "busiest_day": day_counts.most_common(1)[0][0] if day_counts else None,
        "most_active_member": (
            member_counts.most_common(1)[0][0] if member_counts else None
        ),
        "revenue_by_membership_type": revenue_by_type,
    }