from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.db import query

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        address = request.form.get("address", "").strip()
        age = request.form.get("age", "").strip()
        bio = request.form.get("bio", "").strip()

        if not name or not email:
            flash("Name and email are required.", "danger")
            return render_template("auth/signup.html")

        existing = query(
            "SELECT USER_ID FROM USERS WHERE EMAIL = %s",
            (email,),
            fetchone=True,
        )
        if existing:
            flash("Email already registered.", "danger")
            return render_template("auth/signup.html")

        age_val = int(age) if age.isdigit() else None
        query(
            "INSERT INTO USERS (NAME, EMAIL, ADDRESS, AGE, BIO) VALUES (%s, %s, %s, %s, %s)",
            (name, email, address or None, age_val, bio or None),
            commit=True,
        )
        flash("Account created! Please log in with your email.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/signup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()

        user = query(
            "SELECT USER_ID, NAME, EMAIL FROM USERS WHERE EMAIL = %s",
            (email,),
            fetchone=True,
        )
        if not user:
            flash("No account found with that email. Please sign up.", "danger")
            return render_template("auth/login.html")

        session.clear()
        session["user_id"] = user["USER_ID"]
        session["user_name"] = user["NAME"]
        session["email"] = user["EMAIL"]
        flash(f"Welcome back, {user['NAME']}!", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("auth/login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))
