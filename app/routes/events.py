from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from app.db import query
from app.decorators import login_required

events_bp = Blueprint("events", __name__, url_prefix="/events")

RSVP_OPTIONS = ("Going", "Maybe", "Not Going")


def _get_roles():
    return query(
        "SELECT ROLE_ID, RNAME, DESCRIPTION FROM ROLE ORDER BY ROLE_ID",
        fetchall=True,
    ) or []


def _get_venues():
    return query(
        "SELECT VENUE_ID, VENUE_NAME FROM VENUE ORDER BY VENUE_NAME",
        fetchall=True,
    ) or []


@events_bp.route("/search")
def search():
    q = request.args.get("q", "").strip()
    event_type = request.args.get("event_type", "").strip()
    events = []
    if q or event_type:
        pattern = f"%{q}%" if q else "%"
        type_pattern = f"%{event_type}%" if event_type else "%"
        events = query(
            """SELECT e.EVENT_ID, e.EVENT_NAME, e.LOCATION, e.EVENT_TYPE, e.DATE,
                      v.VENUE_NAME,
                      (SELECT COUNT(*) FROM EVENT_PARTICIPATION ep
                       WHERE ep.EVENT_ID = e.EVENT_ID AND ep.RSVP_STATUS = 'Going') AS going_count
               FROM EVENTS e
               LEFT JOIN VENUE v ON e.VENUE_ID = v.VENUE_ID
               WHERE (%s = '' OR e.EVENT_NAME LIKE %s OR e.LOCATION LIKE %s)
                 AND (%s = '' OR e.EVENT_TYPE LIKE %s)
               ORDER BY e.DATE ASC""",
            (q, pattern, pattern, event_type, type_pattern),
            fetchall=True,
        )
    return render_template(
        "events/search.html",
        events=events or [],
        q=q,
        event_type=event_type,
    )


@events_bp.route("/create", methods=["GET", "POST"])
@login_required
def create():
    venues = _get_venues()
    if request.method == "POST":
        event_name = request.form.get("event_name", "").strip()
        location = request.form.get("location", "").strip()
        event_type = request.form.get("event_type", "").strip()
        date = request.form.get("date", "")
        venue_id = request.form.get("venue_id") or None

        if not event_name or not date:
            flash("Event name and date are required.", "danger")
            return render_template("events/form.html", event=None, venues=venues)

        event_id = query(
            """INSERT INTO EVENTS (EVENT_NAME, LOCATION, EVENT_TYPE, DATE, VENUE_ID)
               VALUES (%s, %s, %s, %s, %s)""",
            (
                event_name,
                location or None,
                event_type or None,
                date,
                int(venue_id) if venue_id else None,
            ),
            commit=True,
        )
        flash("Event created successfully!", "success")
        return redirect(url_for("events.detail", event_id=event_id))

    return render_template("events/form.html", event=None, venues=venues)


@events_bp.route("/<int:event_id>")
def detail(event_id):
    event = query(
        """SELECT e.*, v.VENUE_NAME, v.VENUE_ADDRESS,
                  (SELECT COUNT(*) FROM EVENT_PARTICIPATION ep
                   WHERE ep.EVENT_ID = e.EVENT_ID AND ep.RSVP_STATUS = 'Going') AS going_count,
                  (SELECT COUNT(*) FROM EVENT_PARTICIPATION ep
                   WHERE ep.EVENT_ID = e.EVENT_ID AND ep.RSVP_STATUS = 'Maybe') AS maybe_count,
                  (SELECT COUNT(*) FROM EVENT_PARTICIPATION ep
                   WHERE ep.EVENT_ID = e.EVENT_ID AND ep.RSVP_STATUS = 'Not Going') AS not_going_count
           FROM EVENTS e
           LEFT JOIN VENUE v ON e.VENUE_ID = v.VENUE_ID
           WHERE e.EVENT_ID = %s""",
        (event_id,),
        fetchone=True,
    )
    if not event:
        abort(404)

    my_rsvp = None
    my_role_id = None
    if session.get("user_id"):
        part = query(
            "SELECT RSVP_STATUS, ROLE_ID FROM EVENT_PARTICIPATION WHERE USER_ID = %s AND EVENT_ID = %s",
            (session["user_id"], event_id),
            fetchone=True,
        )
        if part:
            my_rsvp = part["RSVP_STATUS"]
            my_role_id = part["ROLE_ID"]

    participants = query(
        """SELECT u.USER_ID, u.NAME, u.EMAIL, ep.RSVP_STATUS, ep.SCORE, r.RNAME
           FROM EVENT_PARTICIPATION ep
           JOIN USERS u ON ep.USER_ID = u.USER_ID
           JOIN ROLE r ON ep.ROLE_ID = r.ROLE_ID
           WHERE ep.EVENT_ID = %s
           ORDER BY FIELD(ep.RSVP_STATUS, 'Going', 'Maybe', 'Not Going'), u.NAME""",
        (event_id,),
        fetchall=True,
    )

    return render_template(
        "events/detail.html",
        event=event,
        my_rsvp=my_rsvp,
        my_role_id=my_role_id,
        participants=participants or [],
        roles=_get_roles(),
        rsvp_options=RSVP_OPTIONS,
    )


@events_bp.route("/<int:event_id>/edit", methods=["GET", "POST"])
@login_required
def edit(event_id):
    event = query("SELECT * FROM EVENTS WHERE EVENT_ID = %s", (event_id,), fetchone=True)
    if not event:
        abort(404)
    venues = _get_venues()

    if request.method == "POST":
        event_name = request.form.get("event_name", "").strip()
        location = request.form.get("location", "").strip()
        event_type = request.form.get("event_type", "").strip()
        date = request.form.get("date", "")
        venue_id = request.form.get("venue_id") or None

        if not event_name or not date:
            flash("Event name and date are required.", "danger")
            return render_template("events/form.html", event=event, venues=venues)

        query(
            """UPDATE EVENTS SET EVENT_NAME=%s, LOCATION=%s, EVENT_TYPE=%s,
               DATE=%s, VENUE_ID=%s WHERE EVENT_ID=%s""",
            (
                event_name,
                location or None,
                event_type or None,
                date,
                int(venue_id) if venue_id else None,
                event_id,
            ),
            commit=True,
        )
        flash("Event updated.", "success")
        return redirect(url_for("events.detail", event_id=event_id))

    return render_template("events/form.html", event=event, venues=venues)


@events_bp.route("/<int:event_id>/delete", methods=["POST"])
@login_required
def delete(event_id):
    query("DELETE FROM EVENTS WHERE EVENT_ID = %s", (event_id,), commit=True)
    flash("Event deleted.", "info")
    return redirect(url_for("main.dashboard"))


@events_bp.route("/<int:event_id>/rsvp", methods=["POST"])
@login_required
def rsvp(event_id):
    rsvp_status = request.form.get("rsvp_status", "Going")
    role_id = request.form.get("role_id", "1")

    if rsvp_status not in RSVP_OPTIONS:
        flash("Invalid RSVP status.", "danger")
        return redirect(url_for("events.detail", event_id=event_id))

    event = query("SELECT EVENT_ID FROM EVENTS WHERE EVENT_ID = %s", (event_id,), fetchone=True)
    if not event:
        abort(404)

    role = query("SELECT ROLE_ID FROM ROLE WHERE ROLE_ID = %s", (int(role_id),), fetchone=True)
    if not role:
        flash("Invalid role selected.", "danger")
        return redirect(url_for("events.detail", event_id=event_id))

    query(
        """INSERT INTO EVENT_PARTICIPATION (SCORE, USER_ID, EVENT_ID, ROLE_ID, RSVP_STATUS)
           VALUES (NULL, %s, %s, %s, %s)
           ON DUPLICATE KEY UPDATE RSVP_STATUS = VALUES(RSVP_STATUS), ROLE_ID = VALUES(ROLE_ID)""",
        (session["user_id"], event_id, int(role_id), rsvp_status),
        commit=True,
    )
    flash("RSVP updated.", "success")
    return redirect(url_for("events.detail", event_id=event_id))


@events_bp.route("/<int:event_id>/rsvp/remove", methods=["POST"])
@login_required
def remove_rsvp(event_id):
    query(
        "DELETE FROM EVENT_PARTICIPATION WHERE USER_ID = %s AND EVENT_ID = %s",
        (session["user_id"], event_id),
        commit=True,
    )
    flash("RSVP removed.", "info")
    return redirect(url_for("events.detail", event_id=event_id))
