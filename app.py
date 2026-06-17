
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date, datetime, timedelta

import database as db
import utils

# App configuration

st.set_page_config(
    page_title="Student Productivity Manager",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

CATEGORIES = ["Study", "Health", "Personal", "Leisure", "Other"]
PRIORITIES  = ["High", "Medium", "Low"]
PRIORITY_COLORS = {"High": "#e74c3c", "Medium": "#f39c12", "Low": "#27ae60"}

db.init_db()

# Session state setup

if "user"              not in st.session_state: st.session_state.user              = None
if "edit_task_id"      not in st.session_state: st.session_state.edit_task_id      = None
if "auth_mode"         not in st.session_state: st.session_state.auth_mode         = "Login"
if "pomo_running"      not in st.session_state: st.session_state.pomo_running      = False
if "pomo_seconds_left" not in st.session_state: st.session_state.pomo_seconds_left = 0
if "pomo_session_type" not in st.session_state: st.session_state.pomo_session_type = "Work"
if "pomo_task_id"      not in st.session_state: st.session_state.pomo_task_id      = None
if "pomo_task_title"   not in st.session_state: st.session_state.pomo_task_title   = ""
if "pomo_total_seconds" not in st.session_state: st.session_state.pomo_total_seconds = 0


# Authentication page

def login_register_page():
    st.title("Student Productivity Manager")
    st.caption("Plan your studies, personal goals, and health routines — all in one place.")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Login")
        with st.form("login_form"):
            username  = st.text_input("Username", key="login_username")
            password  = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button("Login", use_container_width=True)
            if submitted:
                if not username or not password:
                    st.warning("Please enter both username and password.")
                else:
                    user = db.verify_user(username, password)
                    if user:
                        st.session_state.user = user
                        st.success(f"Welcome back, {user['full_name'] or user['username']}.")
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")

    with col2:
        st.subheader("Create an Account")
        with st.form("register_form"):
            full_name        = st.text_input("Full Name")
            email            = st.text_input("Email")
            city             = st.text_input("City (for weather updates)", placeholder="e.g. Jaipur")
            new_username     = st.text_input("Username", key="reg_username")
            new_password     = st.text_input("Password", type="password", key="reg_password")
            confirm_password = st.text_input("Confirm Password", type="password", key="reg_confirm")
            reg_submitted    = st.form_submit_button("Register", use_container_width=True)
            if reg_submitted:
                if not new_username or not new_password:
                    st.warning("Username and password are required.")
                elif new_password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    success, message = db.create_user(
                        new_username, new_password, full_name, email, city
                    )
                    st.success(message) if success else st.error(message)

    st.divider()
    st.info(
        "Tip: Add your city during registration (or under Profile later) to enable "
        "live weather updates on the dashboard."
    )


# Dashboard helpers


def render_weather_and_quote(user):
    col_weather, col_quote = st.columns(2)

    with col_weather:
        st.markdown("#### Current Weather")
        city = user.get("city")
        if not city:
            st.info("Add your city under Profile to see live weather here.")
        else:
            with st.spinner(f"Fetching weather for {city}..."):
                weather = utils.get_weather(city)
            if weather:
                st.metric(
                    label=f"{weather['city']}, {weather['country']}",
                    value=f"{weather['temperature']} °C",
                    delta=weather["description"],
                    delta_color="off",
                )
                st.caption(f"Wind speed: {weather['windspeed']} km/h")
                if utils.is_pleasant_weather(weather):
                    st.success(
                        "Today's weather is pleasant — a good day to schedule any outdoor "
                        "tasks such as a walk, sports session, or errands."
                    )
                else:
                    st.info(
                        "Conditions aren't ideal for outdoor activities today. "
                        "A good opportunity to focus on study or desk work."
                    )
            else:
                st.warning(
                    "Could not fetch weather. Check the city name under Profile, "
                    "or verify your internet connection."
                )

    with col_quote:
        st.markdown("#### Daily Motivation")
        quote, author = utils.get_daily_quote()
        st.markdown(
            f"""
            <div style="padding:1rem; border-left:4px solid #4c8bf5;
                        background-color:rgba(76,139,245,0.07); border-radius:6px;">
                <i>"{quote}"</i><br><br>
                <b>— {author}</b>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _stat_card(label, value, accent, sublabel=""):
    """Render a single styled metric card using HTML. Uses currentColor-safe
    inline styles so it reads cleanly in both light and dark Streamlit themes."""
    sub_html = (
        f"<p style='margin:4px 0 0;font-size:0.78em;opacity:0.55;'>{sublabel}</p>"
        if sublabel else ""
    )
    return (
        f"<div style='border-left:5px solid {accent};"
        f"border-radius:8px;padding:1rem 1.2rem;"
        f"border:1px solid rgba(128,128,128,0.2);"
        f"box-shadow:0 1px 4px rgba(0,0,0,0.12);'>"
        f"<p style='margin:0 0 4px;font-size:0.72em;font-weight:700;"
        f"letter-spacing:0.07em;text-transform:uppercase;opacity:0.6;'>{label}</p>"
        f"<p style='margin:0;font-size:1.95rem;font-weight:800;line-height:1.1;'>{value}</p>"
        f"{sub_html}"
        f"</div>"
    )


def render_stats(user_id):
    stats  = db.get_stats(user_id)
    streak = db.get_streak(user_id)

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.markdown(_stat_card("Total Tasks",        stats["total"],               "#4c8bf5"), unsafe_allow_html=True)
    c2.markdown(_stat_card("Completed",          stats["completed"],           "#27ae60"), unsafe_allow_html=True)
    c3.markdown(_stat_card("Pending",            stats["pending"],             "#f39c12"), unsafe_allow_html=True)
    c4.markdown(_stat_card("Completion Rate",    f"{stats['completion_pct']}%", "#9b59b6"), unsafe_allow_html=True)
    c5.markdown(_stat_card("Streak",             f"{streak}d",                "#e74c3c",
                            sublabel="consecutive days"), unsafe_allow_html=True)

    st.markdown("<div style='margin-top:0.8rem;'></div>", unsafe_allow_html=True)
    if stats["overdue"] > 0:
        st.error(f"You have {stats['overdue']} overdue task(s). See the reminders section below.")


def render_reminders(user_id):
    overdue  = db.get_overdue_tasks(user_id)
    upcoming = db.get_upcoming_tasks(user_id, days_ahead=3)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### Overdue Tasks")
        if overdue:
            for t in overdue:
                st.markdown(
                    f"- **{t['title']}** — {t['category']}, {t['priority']} priority — "
                    f"due {t['due_date']} ({utils.format_days_remaining(t['due_date'])})"
                )
        else:
            st.success("No overdue tasks. Well done.")

    with col2:
        st.markdown("#### Upcoming Deadlines (next 3 days)")
        if upcoming:
            for t in upcoming:
                st.markdown(
                    f"- **{t['title']}** — {t['category']}, {t['priority']} priority — "
                    f"{utils.format_days_remaining(t['due_date'])}"
                )
        else:
            st.info("No deadlines in the next 3 days.")


def render_priority_focus(user_id):
    st.markdown("#### Priority Focus")
    focus_tasks = db.get_priority_focus(user_id, top_n=5)
    if not focus_tasks:
        st.success("All caught up — no urgent pending tasks.")
        return

    for t in focus_tasks:
        days_str  = utils.format_days_remaining(t["due_date"])
        is_overdue = days_str.startswith("Overdue")
        badge_color = PRIORITY_COLORS.get(t["priority"], "#888")
        indicator   = "[ OVERDUE ]" if is_overdue else ""
        st.markdown(
            f"**{t['title']}** "
            f"<span style='background-color:{badge_color}; color:white; padding:1px 8px; "
            f"border-radius:4px; font-size:0.78em;'>{t['priority']}</span> "
            f"<span style='font-size:0.85em; color:#888;'>{t['category']}</span> "
            f"— {days_str} "
            f"<span style='color:#e74c3c; font-size:0.8em; font-weight:600;'>{indicator}</span>",
            unsafe_allow_html=True,
        )


def dashboard_page(user):
    st.title("Dashboard")
    st.markdown(f"**Welcome back, {user['full_name'] or user['username']}.**")
    st.caption(date.today().strftime("%A, %d %B %Y"))

    st.divider()
    render_weather_and_quote(user)

    st.divider()
    render_stats(user["id"])

    st.divider()
    render_reminders(user["id"])

    st.divider()
    render_priority_focus(user["id"])


# Manage Tasks page


def add_task_form(user_id):
    """
    Expander form to create a new task.
    Subtasks can be entered here line-by-line so the user can define
    the task and its checklist in one go. After saving they are stored
    to the DB and can be managed further via Edit Task.
    """
    with st.expander("Add a New Task", expanded=False):
        with st.form("add_task_form", clear_on_submit=True):
            title       = st.text_input("Title *")
            description = st.text_area("Description")

            c1, c2, c3 = st.columns(3)
            with c1: category = st.selectbox("Category", CATEGORIES)
            with c2: priority = st.selectbox("Priority",  PRIORITIES)
            with c3: due_date = st.date_input("Due Date", value=date.today(), min_value=date(2000, 1, 1))

            st.markdown("**Subtasks** *(optional — one per line)*")
            subtasks_raw = st.text_area(
                "Subtasks",
                placeholder="e.g.\nRead chapter 2\nSolve exercises\nSubmit PDF",
                label_visibility="collapsed",
                height=100,
            )

            submitted = st.form_submit_button("Add Task", use_container_width=True)
            if submitted:
                if not title.strip():
                    st.warning("Please enter a task title.")
                else:
                    db.add_task(user_id, title, description, category, priority, due_date)
                    # fetch the task just inserted (highest id for this user)
                    all_tasks = db.get_tasks(user_id)
                    new_task  = max(all_tasks, key=lambda t: t["id"]) if all_tasks else None
                    if new_task and subtasks_raw.strip():
                        for line in subtasks_raw.strip().splitlines():
                            line = line.strip()
                            if line:
                                db.add_subtask(new_task["id"], line)
                    st.success(f"Task '{title}' added.")
                    st.rerun()


def filter_controls():
    st.markdown("#### Search & Filter")
    f1, f2, f3, f4, f5 = st.columns(5)
    with f1: search     = st.text_input("Keyword", placeholder="Search title or description...")
    with f2: category   = st.selectbox("Category", ["All"] + CATEGORIES)
    with f3: priority   = st.selectbox("Priority",  ["All"] + PRIORITIES)
    with f4: status     = st.selectbox("Status",    ["All", "Pending", "Completed"])
    with f5: due_filter = st.date_input("Due date (exact)", value=None, key="due_filter")
    return search, category, priority, status, due_filter


def edit_task_form(task):
    """Edit panel: task fields + subtask management in one place."""
    st.markdown(f"##### Editing: *{task['title']}*")
    with st.form(f"edit_form_{task['id']}"):
        title       = st.text_input("Title *", value=task["title"])
        description = st.text_area("Description", value=task["description"] or "")

        c1, c2, c3 = st.columns(3)
        with c1:
            idx      = CATEGORIES.index(task["category"]) if task["category"] in CATEGORIES else 0
            category = st.selectbox("Category", CATEGORIES, index=idx)
        with c2:
            idx      = PRIORITIES.index(task["priority"]) if task["priority"] in PRIORITIES else 1
            priority = st.selectbox("Priority", PRIORITIES, index=idx)
        with c3:
            try:    current_due = datetime.strptime(task["due_date"], "%Y-%m-%d").date()
            except: current_due = date.today()
            due_date = st.date_input("Due Date", value=current_due)

        col_save, col_cancel = st.columns(2)
        save   = col_save.form_submit_button("Save Changes", use_container_width=True)
        cancel = col_cancel.form_submit_button("Cancel",     use_container_width=True)

        if save:
            if not title.strip():
                st.warning("Title cannot be empty.")
            else:
                db.update_task(task["id"], title, description, category, priority, due_date)
                st.session_state.edit_task_id = None
                st.success("Task updated.")
                st.rerun()
        if cancel:
            st.session_state.edit_task_id = None
            st.rerun()




def render_subtasks(task):
    """Subtask checklist with progress bar, toggle, and add/remove controls."""
    subtasks    = db.get_subtasks(task["id"])
    done, total = db.get_subtask_progress(task["id"])

    if total > 0:
        pct = int((done / total) * 100)
        st.progress(pct / 100, text=f"{done} of {total} completed ({pct}%)")
        for s in subtasks:
            col_check, col_title, col_del = st.columns([0.5, 6, 1])
            checked = bool(s["is_done"])
            new_val = col_check.checkbox(
                "", value=checked,
                key=f"sub_chk_{s['id']}",
                label_visibility="collapsed",
            )
            if new_val != checked:
                db.toggle_subtask(s["id"], new_val)
                st.rerun()
            label = f"~~{s['title']}~~" if checked else s["title"]
            col_title.markdown(f"<span style='font-size:0.9em'>{label}</span>", unsafe_allow_html=True)
            if col_del.button("Remove", key=f"sub_del_{s['id']}"):
                db.delete_subtask(s["id"])
                st.rerun()
    else:
        st.caption("No subtasks yet.")

    with st.form(key=f"add_sub_form_{task['id']}", clear_on_submit=True):
        sub_col1, sub_col2 = st.columns([5, 1])
        new_sub = sub_col1.text_input(
            "New subtask", placeholder="e.g. Read chapter 2",
            label_visibility="collapsed", key=f"new_sub_{task['id']}"
        )
        if sub_col2.form_submit_button("Add") and new_sub.strip():
            db.add_subtask(task["id"], new_sub.strip())
            st.rerun()


def task_card(task):
    is_completed = task["status"] == "Completed"
    days_str     = utils.format_days_remaining(task["due_date"])
    is_overdue   = (not is_completed) and days_str.startswith("Overdue")

    badge_color  = PRIORITY_COLORS.get(task["priority"], "#888")

    
    if is_completed:
        border_color = "#b0b0b0"
        dot_color    = "#27ae60"
    elif is_overdue:
        border_color = "#e74c3c"
        dot_color    = "#e74c3c"
    else:
        border_color = badge_color   
        dot_color    = badge_color

    done_sub, total_sub = db.get_subtask_progress(task["id"])

   
    title_strike = "text-decoration:line-through;opacity:0.5;" if is_completed else "font-weight:600;"
    sub_color    = "#27ae60" if (done_sub == total_sub and total_sub > 0) else "#888888"
    sub_badge    = (
        f"<span style='font-size:0.75em;color:{sub_color};'>"
        f"&nbsp;&nbsp;{done_sub}/{total_sub} subtasks</span>"
    ) if total_sub > 0 else ""

    completed_suffix = (
        f"&nbsp;&nbsp;|&nbsp;&nbsp;Completed:&nbsp;{task['completed_date']}"
        if is_completed and task["completed_date"] else ""
    )
    desc_html = (
        f"<p style='margin:5px 0 0;font-size:0.84em;opacity:0.65;'>{task['description']}</p>"
        if task["description"] else ""
    )

    card_html = (
        f"<div style='border-left:5px solid {border_color};"
        f"border-radius:8px;padding:0.85rem 1.1rem;margin-bottom:0.15rem;"
        f"border:1px solid rgba(128,128,128,0.18);"
        f"box-shadow:0 1px 3px rgba(0,0,0,0.10);'>"
        f"<div style='display:flex;align-items:center;gap:8px;flex-wrap:wrap;'>"
        f"<span style='display:inline-block;width:9px;height:9px;border-radius:50%;"
        f"background:{dot_color};flex-shrink:0;'></span>"
        f"<span style='{title_strike};font-size:1rem;'>{task['title']}</span>"
        f"<span style='background:{badge_color};color:#fff;padding:1px 9px;"
        f"border-radius:4px;font-size:0.72em;font-weight:700;'>{task['priority']}</span>"
        f"<span style='font-size:0.82em;opacity:0.6;'>{task['category']}</span>"
        f"{sub_badge}"
        f"</div>"
        f"<p style='margin:5px 0 0;font-size:0.78em;opacity:0.5;'>"
        f"Created:&nbsp;{task['created_date']}&nbsp;&nbsp;|&nbsp;&nbsp;"
        f"Due:&nbsp;{task['due_date']}&nbsp;({days_str}){completed_suffix}</p>"
        f"{desc_html}"
        f"</div>"
    )
    st.markdown(card_html, unsafe_allow_html=True)

    btn_cols = st.columns([1, 1, 1, 6])
    with btn_cols[0]:
        if not is_completed:
            if st.button("Mark Done", key=f"complete_{task['id']}", use_container_width=True):
                db.set_task_status(task["id"], "Completed")
                st.rerun()
        else:
            if st.button("Reopen", key=f"undo_{task['id']}", use_container_width=True):
                db.set_task_status(task["id"], "Pending")
                st.rerun()
    with btn_cols[1]:
        if st.button("Edit", key=f"edit_{task['id']}", use_container_width=True):
            st.session_state.edit_task_id = (
                task["id"] if st.session_state.edit_task_id != task["id"] else None
            )
            st.rerun()
    with btn_cols[2]:
        if st.button("Delete", key=f"delete_{task['id']}", use_container_width=True):
            db.delete_task(task["id"])
            st.rerun()

    if st.session_state.edit_task_id == task["id"]:
        edit_task_form(task)

    
    with st.container():
        st.markdown("**Subtasks**")
        render_subtasks(task)

    st.markdown("<div style='margin-bottom:0.6rem;'></div>", unsafe_allow_html=True)


def manage_tasks_page(user):
    st.title("Manage Tasks")

    add_task_form(user["id"])

    st.divider()
    search, category, priority, status, due_filter = filter_controls()
    due_date_arg = due_filter if isinstance(due_filter, date) else None

    tasks = db.get_tasks(
        user["id"],
        category=category, priority=priority,
        status=status, search=search, due_date=due_date_arg,
    )

    st.divider()
    st.markdown(f"**{len(tasks)} task(s) found**")

    if not tasks:
        st.info("No tasks match your filters. Adjust the filters above or add a new task.")
        return

    for task in tasks:
        task_card(task)

# Analytics page


def analytics_page(user):
    st.title("Analytics & Insights")

    stats = db.get_stats(user["id"])
    if stats["total"] == 0:
        st.info("Add some tasks first — your analytics will appear here.")
        return

    # Completion trend
    st.markdown("### Task Completion Trend — Last 14 Days")
    trend    = db.get_completion_trend(user["id"], days=14)
    trend_df = pd.DataFrame(trend, columns=["Date", "Tasks Completed"])
    fig_trend = px.line(
        trend_df, x="Date", y="Tasks Completed", markers=True,
        title="Tasks Completed Per Day",
    )
    fig_trend.update_layout(yaxis=dict(dtick=1))
    st.plotly_chart(fig_trend, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Category Breakdown")
        cat_data = db.get_category_breakdown(user["id"])
        if cat_data:
            cat_df           = pd.DataFrame(cat_data)
            cat_df["pending"] = cat_df["total"] - cat_df["completed"]
            cat_melted = cat_df.melt(
                id_vars="category",
                value_vars=["completed", "pending"],
                var_name="Status", value_name="Count",
            )
            cat_melted["Status"] = cat_melted["Status"].map(
                {"completed": "Completed", "pending": "Pending"}
            )
            fig_cat = px.bar(
                cat_melted, x="category", y="Count", color="Status",
                barmode="stack", title="Tasks by Category",
                color_discrete_map={"Completed": "#27ae60", "Pending": "#f39c12"},
            )
            st.plotly_chart(fig_cat, use_container_width=True)

    with col2:
        st.markdown("### Priority Distribution")
        pri_data = db.get_priority_breakdown(user["id"])
        if pri_data:
            pri_df  = pd.DataFrame(pri_data)
            fig_pri = px.pie(
                pri_df, names="priority", values="total",
                title="Tasks by Priority Level",
                color="priority", color_discrete_map=PRIORITY_COLORS,
            )
            st.plotly_chart(fig_pri, use_container_width=True)

    st.markdown("### Overall Completion Status")
    overall_df = pd.DataFrame({
        "Status": ["Completed", "Pending"],
        "Count":  [stats["completed"], stats["pending"]],
    })
    fig_overall = px.pie(
        overall_df, names="Status", values="Count", hole=0.5,
        title=f"Overall — {stats['completion_pct']}% complete",
        color="Status",
        color_discrete_map={"Completed": "#27ae60", "Pending": "#f39c12"},
    )
    st.plotly_chart(fig_overall, use_container_width=True)

# History page


def history_page(user):
    st.title("Completed Task History")

    f1, f2, f3, f4 = st.columns(4)
    with f1: category   = st.selectbox("Category", ["All"] + CATEGORIES, key="hist_cat")
    with f2: priority   = st.selectbox("Priority",  ["All"] + PRIORITIES, key="hist_pri")
    with f3: start_date = st.date_input("From", value=None, key="hist_start")
    with f4: end_date   = st.date_input("To",   value=None, key="hist_end")

    history = db.get_completed_history(
        user["id"],
        category=category, priority=priority,
        start_date=start_date if isinstance(start_date, date) else None,
        end_date=end_date   if isinstance(end_date,   date) else None,
    )

    st.markdown(f"**{len(history)} record(s) found**")

    if not history:
        st.info("No completed tasks match these filters.")
        return

    df = pd.DataFrame(history)[
        ["title", "category", "priority", "created_date", "due_date", "completed_date", "description"]
    ]
    df.columns = ["Title", "Category", "Priority", "Created", "Due Date", "Completed On", "Description"]
    st.dataframe(df, use_container_width=True, hide_index=True)


# Profile / Settings page


def profile_page(user):
    st.title("Profile & Settings")

    st.markdown("### Your Profile")
    with st.form("profile_form"):
        full_name = st.text_input("Full Name", value=user.get("full_name") or "")
        email     = st.text_input("Email",     value=user.get("email")     or "")
        city      = st.text_input("City (used for weather)", value=user.get("city") or "")
        submitted = st.form_submit_button("Save Changes")
        if submitted:
            db.update_user_profile(user["id"], full_name, email, city)
            st.session_state.user["full_name"] = full_name
            st.session_state.user["email"]     = email
            st.session_state.user["city"]      = city
            st.success("Profile updated.")

    st.divider()
    st.markdown("### About")
    st.write(
        "**Student Productivity Manager** is built with Python, Streamlit, "
        "SQLite, and the Open-Meteo and ZenQuotes APIs. All data is stored "
        "locally in a SQLite database file."
    )


# Pomodoro Timer page

POMO_PRESETS = {
    "Work (25 min)":       ("Work",         25),
    "Short Break (5 min)": ("Short Break",   5),
    "Long Break (15 min)": ("Long Break",   15),
    "Custom":              ("Work",          0),
}


def pomodoro_page(user):
    import streamlit.components.v1 as components

    st.title("Focus Timer — Pomodoro")
    st.caption(
        "Work in focused 25-minute sessions with short breaks in between. "
        "After four sessions, take a longer break."
    )

    # Stats
    stats = db.get_pomodoro_stats(user["id"])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Sessions",    stats["total_sessions"])
    c2.metric("Total Focus Time",  f"{stats['total_minutes']} min")
    c3.metric("Today's Sessions",  stats["today_sessions"])
    c4.metric("Most Focused Task", stats["top_task"])

    st.divider()

    col_config, col_timer = st.columns([1, 1])

    with col_config:
        st.markdown("### Session Setup")

        preset_choice            = st.selectbox("Preset", list(POMO_PRESETS.keys()), key="pomo_preset_choice")
        session_type, preset_mins = POMO_PRESETS[preset_choice]

        if preset_choice == "Custom":
            duration_mins = st.number_input(
                "Duration (minutes)", min_value=1, max_value=120,
                value=25, step=1, key="pomo_custom_mins"
            )
            session_type = st.selectbox(
                "Session type", ["Work", "Short Break", "Long Break"], key="pomo_custom_type"
            )
        else:
            duration_mins = preset_mins
            st.info(f"Duration: **{duration_mins} minutes** — {session_type}")

        pending_tasks    = db.get_tasks(user["id"], status="Pending")
        task_options     = {t["title"]: t["id"] for t in pending_tasks}
        task_options_list = ["— No specific task —"] + list(task_options.keys())

        linked_task_label = st.selectbox("Link to task (optional)", task_options_list, key="pomo_linked_task")
        linked_task_id    = task_options.get(linked_task_label)
        linked_task_title = linked_task_label if linked_task_label != "— No specific task —" else ""

    with col_timer:
        st.markdown("### Timer")

        duration_secs = duration_mins * 60

        timer_html = f"""
        <style>
          body {{ margin:0; font-family:sans-serif; background:transparent; }}
          #timer-display {{
            font-size:5rem; font-weight:700; text-align:center;
            color:#e74c3c; letter-spacing:4px; margin:0.5rem 0;
          }}
          .pomo-btn {{
            display:inline-block; padding:0.55rem 1.5rem; margin:0.3rem;
            border:none; border-radius:6px; font-size:1rem;
            font-weight:600; cursor:pointer; letter-spacing:0.5px;
          }}
          #btn-start {{ background:#27ae60; color:white; }}
          #btn-pause {{ background:#f39c12; color:white; }}
          #btn-reset {{ background:#95a5a6; color:white; }}
          #status-msg {{ text-align:center; font-size:0.9rem; margin-top:0.4rem; color:#555; }}
          .center {{ text-align:center; }}
          #ring-wrap {{ display:flex; justify-content:center; margin:0.5rem 0; }}
          circle.bg   {{ fill:none; stroke:#ecf0f1; stroke-width:8; }}
          circle.prog {{ fill:none; stroke:#e74c3c; stroke-width:8;
                         stroke-linecap:round; transition:stroke-dashoffset 1s linear; }}
        </style>

        <div id="ring-wrap">
          <svg width="160" height="160" viewBox="0 0 160 160">
            <circle class="bg"   cx="80" cy="80" r="70"></circle>
            <circle class="prog" cx="80" cy="80" r="70"
                    stroke-dasharray="439.82" stroke-dashoffset="0"
                    id="progress-ring" transform="rotate(-90 80 80)"></circle>
          </svg>
        </div>
        <div id="timer-display">--:--</div>
        <div class="center">
          <button class="pomo-btn" id="btn-start" onclick="startTimer()">Start</button>
          <button class="pomo-btn" id="btn-pause" onclick="pauseTimer()" disabled>Pause</button>
          <button class="pomo-btn" id="btn-reset" onclick="resetTimer()">Reset</button>
        </div>
        <div id="status-msg">Ready — click Start when you are.</div>
        <div style="height:24px;"></div>

        <script>
          const TOTAL   = {duration_secs};
          const CIRC    = 2 * Math.PI * 70;
          let remaining = TOTAL;
          let timer     = null;
          let running   = false;
          let finished  = false;

          const display  = document.getElementById("timer-display");
          const ring     = document.getElementById("progress-ring");
          const msg      = document.getElementById("status-msg");
          const btnStart = document.getElementById("btn-start");
          const btnPause = document.getElementById("btn-pause");

          function fmt(s) {{
            return String(Math.floor(s/60)).padStart(2,'0') + ':' + String(s%60).padStart(2,'0');
          }}

          function updateRing() {{
            ring.style.strokeDashoffset = CIRC * (1 - remaining / TOTAL);
          }}

          function tick() {{
            if (remaining <= 0) {{
              clearInterval(timer);
              running = false; finished = true;
              display.textContent    = "00:00";
              display.style.color    = "#27ae60";
              msg.textContent        = "Session complete. Well done.";
              beep();
              return;
            }}
            remaining--;
            display.textContent = fmt(remaining);
            updateRing();
          }}

          function startTimer() {{
            if (running || finished) return;
            running = true;
            btnStart.disabled = true;
            btnPause.disabled = false;
            msg.textContent   = "Focusing — stay on task.";
            timer = setInterval(tick, 1000);
            display.textContent = fmt(remaining);
            updateRing();
          }}

          function pauseTimer() {{
            if (!running) return;
            clearInterval(timer);
            running = false;
            btnStart.disabled = false;
            btnPause.disabled = true;
            msg.textContent   = "Paused — click Start to resume.";
          }}

          function resetTimer() {{
            clearInterval(timer);
            running = false; finished = false; remaining = TOTAL;
            display.textContent        = fmt(TOTAL);
            display.style.color        = "#e74c3c";
            ring.style.strokeDashoffset = 0;
            msg.textContent            = "Ready — click Start when you are.";
            btnStart.disabled = false;
            btnPause.disabled = true;
          }}

          function beep() {{
            try {{
              const ctx = new (window.AudioContext || window.webkitAudioContext)();
              [0, 0.3, 0.6].forEach(delay => {{
                let osc  = ctx.createOscillator();
                let gain = ctx.createGain();
                osc.connect(gain); gain.connect(ctx.destination);
                osc.frequency.value = 880;
                gain.gain.setValueAtTime(0.6, ctx.currentTime + delay);
                gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + delay + 0.25);
                osc.start(ctx.currentTime + delay);
                osc.stop(ctx.currentTime  + delay + 0.25);
              }});
            }} catch(e) {{}}
          }}

          display.textContent = fmt(TOTAL);
          updateRing();
        </script>
        """
        components.html(timer_html, height=420)

        st.markdown("---")
        st.markdown("**Log this session** *(after the timer finishes above)*")

        
        if "pomo_logged" not in st.session_state:
            st.session_state.pomo_logged = False

        if st.session_state.pomo_logged:
            st.success("Session already logged. Click Reset on the timer above to start a new cycle.")
        else:
            log_col1, log_col2 = st.columns(2)
            log_completed = log_col1.button("Log as Completed",      use_container_width=True, key="pomo_log_done")
            log_skipped   = log_col2.button("Log as Partial / Skipped", use_container_width=True, key="pomo_log_skip")

            if log_completed or log_skipped:
                db.log_pomodoro_session(
                    user_id=user["id"],
                    task_id=linked_task_id,
                    task_title=linked_task_title,
                    duration_minutes=duration_mins,
                    session_type=session_type,
                    completed=log_completed,
                )
                st.session_state.pomo_logged = True
                st.success("Session logged.") if log_completed else st.info("Session logged as partial.")
                st.rerun()

    
        if st.button("Start New Cycle (Reset Log)", key="pomo_reset_log", use_container_width=True):
            st.session_state.pomo_logged = False
            st.rerun()

    
    st.divider()
    st.markdown("### Session Activity — Last 7 Days")
    history_done    = db.get_pomodoro_history(user["id"], days=7, completed_only=True)
    history_partial = db.get_pomodoro_history(user["id"], days=7, completed_only=False)

    if any(c > 0 for _, c in history_done) or any(c > 0 for _, c in history_partial):
        dates         = [d for d, _ in history_done]
        done_counts   = [c for _, c in history_done]
        partial_counts = [c for _, c in history_partial]

        pomo_df = pd.DataFrame({
            "Date":     dates,
            "Completed": done_counts,
            "Partial / Skipped": partial_counts,
        })
        pomo_melted = pomo_df.melt(id_vars="Date", var_name="Type", value_name="Sessions")
        fig = px.bar(
            pomo_melted, x="Date", y="Sessions", color="Type",
            barmode="stack",
            title="Focus Sessions per Day (Completed vs Partial)",
            color_discrete_map={"Completed": "#e74c3c", "Partial / Skipped": "#f39c12"},
        )
        fig.update_layout(yaxis=dict(dtick=1))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No sessions logged this week yet.")


# Main navigation


def main():
    if st.session_state.user is None:
        login_register_page()
        return

    user = st.session_state.user

    with st.sidebar:
        st.title("Productivity Manager")
        st.markdown(f"**{user['full_name'] or user['username']}**")
        st.caption(date.today().strftime("%d %B %Y"))
        st.divider()
        page = st.radio(
            "Navigation",
            ["Dashboard", "Manage Tasks", "Focus Timer", "Analytics", "History", "Profile"],
        )
        st.divider()
        if st.button("Logout", use_container_width=True):
            st.session_state.user         = None
            st.session_state.edit_task_id = None
            st.rerun()

    if   page == "Dashboard":    dashboard_page(user)
    elif page == "Manage Tasks": manage_tasks_page(user)
    elif page == "Focus Timer":  pomodoro_page(user)
    elif page == "Analytics":    analytics_page(user)
    elif page == "History":      history_page(user)
    elif page == "Profile":      profile_page(user)


if __name__ == "__main__":
    main()
