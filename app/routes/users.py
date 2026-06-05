from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from app.db import query
from app.decorators import login_required

users_bp = Blueprint("users", __name__, url_prefix="/users")


@users_bp.route("/profile")
@login_required
def my_profile():
    return redirect(url_for("users.profile", user_id=session["user_id"]))


@users_bp.route("/<int:user_id>")
def profile(user_id):
    user = query(
        "SELECT USER_ID, NAME, EMAIL, ADDRESS, AGE, BIO FROM USERS WHERE USER_ID = %s",
        (user_id,),
        fetchone=True,
    )
    if not user:
        abort(404)

    stats = query(
        """SELECT
             (SELECT COUNT(*) FROM EVENT_PARTICIPATION ep
              WHERE ep.USER_ID = %s AND ep.RSVP_STATUS = 'Going') AS events_attending
           """,
        (user_id,),
        fetchone=True,
    )

    participations = query(
        """SELECT e.EVENT_ID, e.EVENT_NAME, e.DATE, e.EVENT_TYPE, ep.RSVP_STATUS, r.RNAME
           FROM EVENT_PARTICIPATION ep
           JOIN EVENTS e ON ep.EVENT_ID = e.EVENT_ID
           JOIN ROLE r ON ep.ROLE_ID = r.ROLE_ID
           WHERE ep.USER_ID = %s
           ORDER BY e.DATE DESC
           LIMIT 10""",
        (user_id,),
        fetchall=True,
    )

    return render_template(
        "users/profile.html",
        profile_user=user,
        stats=stats,
        participations=participations or [],
        is_self=session.get("user_id") == user_id,
    )


@users_bp.route("/<int:user_id>/edit", methods=["GET", "POST"])
@login_required
def edit_profile(user_id):
    if session["user_id"] != user_id:
        abort(403)

    user = query(
        "SELECT USER_ID, NAME, EMAIL, ADDRESS, AGE, BIO FROM USERS WHERE USER_ID = %s",
        (user_id,),
        fetchone=True,
    )
    if not user:
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        address = request.form.get("address", "").strip()
        age = request.form.get("age", "").strip()
        bio = request.form.get("bio", "").strip()
        age_val = int(age) if age.isdigit() else None

        query(
            "UPDATE USERS SET NAME=%s, ADDRESS=%s, AGE=%s, BIO=%s WHERE USER_ID=%s",
            (name, address or None, age_val, bio or None, user_id),
            commit=True,
        )
        session["user_name"] = name
        flash("Profile updated.", "success")
        return redirect(url_for("users.profile", user_id=user_id))

    return render_template("users/edit_profile.html", profile_user=user)
