# Gym Membership Attendance Tracker

## Database Setup
1. Start MySQL (e.g. XAMPP Control Panel -> Start MySQL).
2. Open http://localhost/phpmyadmin -> SQL tab -> run:
   CREATE DATABASE IF NOT EXISTS gym_tracker;
3. The `visits` table is created automatically on first run with VARCHAR columns.
4. If your MySQL username/password is not root / empty, update DB_CONFIG in main.py.

## Run
    pip install -r requirements.txt
    python -m uvicorn main:app --reload

Base URL: http://127.0.0.1:8000

## Endpoints
- POST /visits
- GET /visits
- GET /visits/{id}
- PUT /visits/{id}
- DELETE /visits/{id}
- GET /reports/attendance-summary

## Sample records (POST /visits, one at a time)
    {"member_name": "Ana Cruz", "membership_type": "Monthly", "visit_date": "2026-12-01", "check_in_time": "07:00", "check_out_time": "08:30", "fee_paid": 50}
    {"member_name": "Ben Santos", "membership_type": "Annual", "visit_date": "2026-12-03", "check_in_time": "18:00", "check_out_time": "19:30", "fee_paid": 0}
    {"member_name": "Carla Reyes", "membership_type": "Walk-in", "visit_date": "2026-12-05", "check_in_time": "09:00", "check_out_time": "10:00", "fee_paid": 75}

## Tests in Thunder Client
1. Add the 3 samples. The report shows total_visits 3, total_revenue 125, average_visit_minutes 80, busiest_day "Tuesday" (dates are Tue/Thu/Sat so it returns the first), most_active_member "Ana Cruz" (1 visit), revenue_by_membership_type { Monthly: 50, Annual: 0, Walk-in: 75 }.
2. PUT /visits/1 with the first sample but fee_paid changed to 60. The report shows total_revenue 135 and Monthly 60.
3. POST with "membership_type": "Lost". Expect error 422.
4. POST with "fee_paid": -5. Expect error 422.
5. GET /visits/999. Expect error 404.
6. DELETE /visits/3. The report shows total_visits 2.
