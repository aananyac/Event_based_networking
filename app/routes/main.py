from flask import Blueprint, render_template, session, redirect, url_for
from app.db import query
from app.decorators import login_required

main_bp = Blueprint("main", __name__)


def _event_list_sql(extra_where="", limit=""):
    return f"""
        SELECT e.EVENT_ID, e.EVENT_NAME, e.LOCATION, e.EVENT_TYPE, e.DATE,
               v.VENUE_NAME,
               (SELECT COUNT(*) FROM EVENT_PARTICIPATION ep
                WHERE ep.EVENT_ID = e.EVENT_ID AND ep.RSVP_STATUS = 'Going') AS going_count,
               (SELECT COUNT(*) FROM EVENT_PARTICIPATION ep
                WHERE ep.EVENT_ID = e.EVENT_ID AND ep.RSVP_STATUS = 'Maybe') AS maybe_count
        FROM EVENTS e
        LEFT JOIN VENUE v ON e.VENUE_ID = v.VENUE_ID
        {extra_where}
        ORDER BY e.DATE ASC
        {limit}
    """


@main_bp.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))
    upcoming = query(
        _event_list_sql("WHERE e.DATE >= CURDATE()", "LIMIT 6"),
        fetchall=True,
    )
    return render_template("index.html", events=upcoming or [])


@main_bp.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    events = query(
        _event_list_sql("WHERE e.DATE >= CURDATE()", "LIMIT 30"),
        fetchall=True,
    )
    my_events = query(
        """SELECT e.EVENT_ID, e.EVENT_NAME, e.DATE, e.EVENT_TYPE, ep.RSVP_STATUS, r.RNAME
           FROM EVENT_PARTICIPATION ep
           JOIN EVENTS e ON ep.EVENT_ID = e.EVENT_ID
           JOIN ROLE r ON ep.ROLE_ID = r.ROLE_ID
           WHERE ep.USER_ID = %s AND e.DATE >= CURDATE()
           ORDER BY e.DATE ASC""",
        (user_id,),
        fetchall=True,
    )
    stats = query(
        """SELECT
             (SELECT COUNT(*) FROM EVENT_PARTICIPATION
              WHERE USER_ID = %s AND RSVP_STATUS = 'Going') AS attending,
             (SELECT COUNT(*) FROM EVENTS) AS total_events
           """,
        (user_id,),
        fetchone=True,
    )
    return render_template(
        "dashboard.html",
        events=events or [],
        my_events=my_events or [],
        stats=stats,
    )
