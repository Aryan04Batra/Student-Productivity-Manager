
import sqlite3
import hashlib
from datetime import datetime, date, timedelta

DB_NAME = "productivity.db"


# Connection & Initialization

def get_connection():
    """Return a SQLite connection with row access by column name."""
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the users and tasks tables if they don't already exist."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            full_name TEXT,
            email TEXT,
            city TEXT,
            created_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            category TEXT,
            priority TEXT,
            created_date TEXT,
            due_date TEXT,
            status TEXT DEFAULT 'Pending',
            completed_date TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS subtasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            is_done INTEGER DEFAULT 0,
            created_at TEXT,
            FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS pomodoro_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            task_id INTEGER,
            task_title TEXT,
            duration_minutes INTEGER NOT NULL,
            session_type TEXT DEFAULT 'Work',
            started_at TEXT,
            completed INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE SET NULL
        )
    """)

    conn.commit()
    conn.close()

# Password helper

def hash_password(password: str) -> str:
    """Return a SHA-256 hash of the given password."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


# User account functions


def create_user(username, password, full_name, email, city):
    """Create a new user account. Returns (success: bool, message: str)."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """INSERT INTO users (username, password, full_name, email, city, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (username.strip(), hash_password(password), full_name.strip(),
             email.strip(), city.strip(), datetime.now().isoformat())
        )
        conn.commit()
        return True, "Account created successfully! Please log in."
    except sqlite3.IntegrityError:
        return False, "That username is already taken. Please choose another."
    finally:
        conn.close()


def verify_user(username, password):
    """Return the user record (dict) if credentials are valid, else None."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM users WHERE username = ? AND password = ?",
        (username.strip(), hash_password(password))
    )
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def update_user_profile(user_id, full_name, email, city):
    """Update editable profile fields for a user."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE users SET full_name=?, email=?, city=? WHERE id=?",
        (full_name.strip(), email.strip(), city.strip(), user_id)
    )
    conn.commit()
    conn.close()

# Task CRUD operations

def add_task(user_id, title, description, category, priority, due_date):
    """Insert a new task for the given user."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO tasks
           (user_id, title, description, category, priority, created_date, due_date, status, completed_date)
           VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending', NULL)""",
        (user_id, title.strip(), description.strip(), category, priority,
         date.today().isoformat(), due_date.isoformat() if hasattr(due_date, "isoformat") else due_date)
    )
    conn.commit()
    conn.close()


def update_task(task_id, title, description, category, priority, due_date):
    """Update an existing task's editable fields."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """UPDATE tasks
           SET title=?, description=?, category=?, priority=?, due_date=?
           WHERE id=?""",
        (title.strip(), description.strip(), category, priority,
         due_date.isoformat() if hasattr(due_date, "isoformat") else due_date, task_id)
    )
    conn.commit()
    conn.close()


def delete_task(task_id):
    """Permanently delete a task."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    conn.commit()
    conn.close()


def set_task_status(task_id, new_status):
    """Mark a task as 'Completed' or 'Pending'."""
    conn = get_connection()
    cur = conn.cursor()
    completed_date = date.today().isoformat() if new_status == "Completed" else None
    cur.execute(
        "UPDATE tasks SET status=?, completed_date=? WHERE id=?",
        (new_status, completed_date, task_id)
    )
    conn.commit()
    conn.close()


def get_tasks(user_id, category=None, priority=None, status=None, search=None, due_date=None):
    """
    Return a list of task dicts for the user, optionally filtered by
    category, priority, status, due_date, and/or a text search on
    title/description.
    """
    conn = get_connection()
    cur = conn.cursor()

    query = "SELECT * FROM tasks WHERE user_id=?"
    params = [user_id]

    if category and category != "All":
        query += " AND category=?"
        params.append(category)

    if priority and priority != "All":
        query += " AND priority=?"
        params.append(priority)

    if status and status != "All":
        query += " AND status=?"
        params.append(status)

    if due_date:
        query += " AND due_date=?"
        params.append(due_date.isoformat() if hasattr(due_date, "isoformat") else due_date)

    if search:
        query += " AND (title LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    query += " ORDER BY due_date ASC, priority ASC"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_task_by_id(task_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM tasks WHERE id=?", (task_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None

# Dashboard statistics

def get_stats(user_id):
    """Return overall task statistics for the dashboard."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM tasks WHERE user_id=?", (user_id,))
    total = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM tasks WHERE user_id=? AND status='Completed'", (user_id,))
    completed = cur.fetchone()[0]

    pending = total - completed

    today_str = date.today().isoformat()
    cur.execute(
        "SELECT COUNT(*) FROM tasks WHERE user_id=? AND status='Pending' AND due_date < ?",
        (user_id, today_str)
    )
    overdue = cur.fetchone()[0]

    conn.close()

    completion_pct = round((completed / total) * 100, 1) if total > 0 else 0.0

    return {
        "total": total,
        "completed": completed,
        "pending": pending,
        "overdue": overdue,
        "completion_pct": completion_pct,
    }


def get_streak(user_id):
    """
    Calculate the current 'productivity streak': the number of consecutive
    days (ending today or yesterday) on which the user completed at least
    one task.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT DISTINCT completed_date FROM tasks
           WHERE user_id=? AND completed_date IS NOT NULL
           ORDER BY completed_date DESC""",
        (user_id,)
    )
    rows = cur.fetchall()
    conn.close()

    if not rows:
        return 0

    completed_dates = set()
    for r in rows:
        try:
            completed_dates.add(datetime.strptime(r[0], "%Y-%m-%d").date())
        except (TypeError, ValueError):
            continue

    today = date.today()

    cursor_date = today if today in completed_dates else today - timedelta(days=1)

    streak = 0
    while cursor_date in completed_dates:
        streak += 1
        cursor_date -= timedelta(days=1)

    return streak

# Reminders / focus helpers

def get_overdue_tasks(user_id):
    """Return pending tasks whose due date has already passed."""
    today_str = date.today().isoformat()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT * FROM tasks WHERE user_id=? AND status='Pending' AND due_date < ?
           ORDER BY due_date ASC""",
        (user_id, today_str)
    )
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_upcoming_tasks(user_id, days_ahead=3):
    """Return pending tasks due within the next `days_ahead` days (inclusive)."""
    today = date.today()
    end_date = (today + timedelta(days=days_ahead)).isoformat()
    today_str = today.isoformat()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT * FROM tasks WHERE user_id=? AND status='Pending'
           AND due_date >= ? AND due_date <= ?
           ORDER BY due_date ASC""",
        (user_id, today_str, end_date)
    )
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_priority_focus(user_id, top_n=5):
    """
    Return a ranked list of pending tasks that need the most immediate
    attention — overdue tasks first, then High priority tasks sorted by
    nearest due date.
    """
    pending = get_tasks(user_id, status="Pending")
    today = date.today()

    def task_due_date(t):
        try:
            return datetime.strptime(t["due_date"], "%Y-%m-%d").date()
        except (TypeError, ValueError):
            return today + timedelta(days=999)  # tasks without a due date go last

    priority_rank = {"High": 0, "Medium": 1, "Low": 2}

    def sort_key(t):
        due = task_due_date(t)
        is_overdue = 0 if due < today else 1
        return (is_overdue, due, priority_rank.get(t["priority"], 3))

    pending_sorted = sorted(pending, key=sort_key)
    return pending_sorted[:top_n]

# Analytics helpers

def get_category_breakdown(user_id):
    """Return per-category totals and completion counts."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT category,
                  COUNT(*) AS total,
                  SUM(CASE WHEN status='Completed' THEN 1 ELSE 0 END) AS completed
           FROM tasks WHERE user_id=?
           GROUP BY category""",
        (user_id,)
    )
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_priority_breakdown(user_id):
    """Return task counts grouped by priority level."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT priority, COUNT(*) AS total,
                  SUM(CASE WHEN status='Completed' THEN 1 ELSE 0 END) AS completed
           FROM tasks WHERE user_id=?
           GROUP BY priority""",
        (user_id,)
    )
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_completion_trend(user_id, days=14):
    """
    Return the number of tasks completed per day for the last `days` days,
    as a list of (date_str, count) tuples in chronological order.
    """
    conn = get_connection()
    cur = conn.cursor()
    start_date = (date.today() - timedelta(days=days - 1)).isoformat()
    cur.execute(
        """SELECT completed_date, COUNT(*) AS cnt FROM tasks
           WHERE user_id=? AND status='Completed' AND completed_date >= ?
           GROUP BY completed_date""",
        (user_id, start_date)
    )
    rows = {r[0]: r[1] for r in cur.fetchall()}
    conn.close()

    result = []
    for i in range(days):
        d = (date.today() - timedelta(days=days - 1 - i)).isoformat()
        result.append((d, rows.get(d, 0)))
    return result

# Subtask operations

def add_subtask(task_id, title):
    """Add a subtask (checklist item) under a parent task."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO subtasks (task_id, title, is_done, created_at) VALUES (?, ?, 0, ?)",
        (task_id, title.strip(), datetime.now().isoformat())
    )
    conn.commit()
    conn.close()


def get_subtasks(task_id):
    """Return all subtasks for a given task, ordered by creation time."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM subtasks WHERE task_id=? ORDER BY id ASC", (task_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def toggle_subtask(subtask_id, is_done: bool):
    """Mark a subtask done (True) or undone (False)."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE subtasks SET is_done=? WHERE id=?", (1 if is_done else 0, subtask_id))
    conn.commit()
    conn.close()


def delete_subtask(subtask_id):
    """Permanently delete a subtask."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM subtasks WHERE id=?", (subtask_id,))
    conn.commit()
    conn.close()


def get_subtask_progress(task_id):
    """
    Return (done_count, total_count) for a task's subtasks.
    Both will be 0 if the task has no subtasks.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*), SUM(is_done) FROM subtasks WHERE task_id=?", (task_id,))
    row = cur.fetchone()
    conn.close()
    total = row[0] or 0
    done = int(row[1] or 0)
    return done, total

# Pomodoro session operations

def log_pomodoro_session(user_id, task_id, task_title, duration_minutes, session_type, completed):
    """
    Record a completed (or abandoned) pomodoro session.
    session_type: 'Work' | 'Short Break' | 'Long Break'
    completed: bool — True if the timer ran to zero, False if cancelled early.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO pomodoro_sessions
           (user_id, task_id, task_title, duration_minutes, session_type, started_at, completed)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (user_id,
         task_id if task_id else None,
         task_title or "General Focus",
         duration_minutes,
         session_type,
         datetime.now().isoformat(),
         1 if completed else 0)
    )
    conn.commit()
    conn.close()


def get_pomodoro_stats(user_id):
    """
    Return overall pomodoro statistics for the current user.
    """
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT COUNT(*) FROM pomodoro_sessions WHERE user_id=? AND session_type='Work' AND completed=1",
        (user_id,)
    )
    total_sessions = cur.fetchone()[0]

    cur.execute(
        "SELECT SUM(duration_minutes) FROM pomodoro_sessions WHERE user_id=? AND session_type='Work' AND completed=1",
        (user_id,)
    )
    total_minutes = cur.fetchone()[0] or 0

    today_str = date.today().isoformat()
    cur.execute(
        """SELECT COUNT(*) FROM pomodoro_sessions
           WHERE user_id=? AND session_type='Work' AND completed=1
           AND DATE(started_at)=?""",
        (user_id, today_str)
    )
    today_sessions = cur.fetchone()[0]

    cur.execute(
        """SELECT task_title, COUNT(*) AS cnt FROM pomodoro_sessions
           WHERE user_id=? AND session_type='Work' AND completed=1 AND task_title IS NOT NULL
           GROUP BY task_title ORDER BY cnt DESC LIMIT 1""",
        (user_id,)
    )
    top_row = cur.fetchone()
    top_task = top_row[0] if top_row else "—"

    conn.close()
    return {
        "total_sessions": total_sessions,
        "total_minutes": total_minutes,
        "today_sessions": today_sessions,
        "top_task": top_task,
    }


def get_pomodoro_history(user_id, days=7, completed_only=True):
    """
    Return work-session counts per day for the last `days` days.
    completed_only=True  -> only sessions marked completed=1
    completed_only=False -> only sessions marked completed=0 (partial/skipped)
    Returns list of (date_str, count) tuples in chronological order.
    """
    conn = get_connection()
    cur = conn.cursor()
    start_date  = (date.today() - timedelta(days=days - 1)).isoformat()
    completed_val = 1 if completed_only else 0
    cur.execute(
        """SELECT DATE(started_at) AS day, COUNT(*) AS cnt
           FROM pomodoro_sessions
           WHERE user_id=? AND session_type='Work' AND completed=? AND day >= ?
           GROUP BY day""",
        (user_id, completed_val, start_date)
    )
    rows = {r[0]: r[1] for r in cur.fetchall()}
    conn.close()

    result = []
    for i in range(days):
        d = (date.today() - timedelta(days=days - 1 - i)).isoformat()
        result.append((d, rows.get(d, 0)))
    return result


def get_completed_history(user_id, category=None, priority=None, start_date=None, end_date=None):
    """Return completed tasks, optionally filtered, ordered by completion date (most recent first)."""
    conn = get_connection()
    cur = conn.cursor()
    query = "SELECT * FROM tasks WHERE user_id=? AND status='Completed'"
    params = [user_id]

    if category and category != "All":
        query += " AND category=?"
        params.append(category)
    if priority and priority != "All":
        query += " AND priority=?"
        params.append(priority)
    if start_date:
        query += " AND completed_date >= ?"
        params.append(start_date.isoformat() if hasattr(start_date, "isoformat") else start_date)
    if end_date:
        query += " AND completed_date <= ?"
        params.append(end_date.isoformat() if hasattr(end_date, "isoformat") else end_date)

    query += " ORDER BY completed_date DESC"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]
