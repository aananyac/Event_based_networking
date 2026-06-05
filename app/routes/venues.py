from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.db import query
from app.decorators import login_required

venues_bp = Blueprint("venues", __name__, url_prefix="/venues")


@venues_bp.route("/")
def list_venues():
    venues = query(
        "SELECT VENUE_ID, VENUE_NAME, VENUE_ADDRESS FROM VENUE ORDER BY VENUE_NAME",
        fetchall=True,
    )
    return render_template("venues/list.html", venues=venues or [])


@venues_bp.route("/create", methods=["GET", "POST"])
@login_required
def create():
    if request.method == "POST":
        name = request.form.get("venue_name", "").strip()
        address = request.form.get("venue_address", "").strip()
        if not name:
            flash("Venue name is required.", "danger")
            return render_template("venues/form.html")

        query(
            "INSERT INTO VENUE (VENUE_NAME, VENUE_ADDRESS) VALUES (%s, %s)",
            (name, address or None),
            commit=True,
        )
        flash("Venue added.", "success")
        return redirect(url_for("venues.list_venues"))

    return render_template("venues/form.html")
