"""BOOKMYCAR.COM - reconstructed Car Rental System project.

Built from the supplied report/PPT workflow: home, car catalogue, booking,
checkout/bank selection, customer account, feedback, and admin management.
"""

import os
import re
import secrets
from datetime import date, datetime
from functools import wraps

import mysql.connector
from flask import (
    Flask, abort, flash, redirect, render_template, request, session, url_for
)
from dotenv import load_dotenv
from mysql.connector import Error
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret-before-deployment")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "car_rental"),
    "charset": "utf8mb4",
    "use_unicode": True,
}

BANKS = ["SBI BANK", "PNB BANK", "ICICI BANK", "HDFC BANK"]


def get_db():
    """Open a new MySQL connection for the current request."""
    return mysql.connector.connect(**DB_CONFIG)


def fetch_one(sql, params=()):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchone()
    finally:
        cursor.close()
        connection.close()


def fetch_all(sql, params=()):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def execute(sql, params=()):
    connection = get_db()
    cursor = connection.cursor()
    try:
        cursor.execute(sql, params)
        connection.commit()
        return cursor.lastrowid
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to view that page.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            flash("Admin login is required.", "warning")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped


def get_car(car_id):
    car = fetch_one("SELECT * FROM cars WHERE id = %s AND is_active = 1", (car_id,))
    if car is None:
        abort(404)
    return car


def is_car_available(car_id, pickup_date, return_date):
    conflict = fetch_one(
        """SELECT id FROM bookings
           WHERE car_id = %s
             AND status IN ('Pending', 'Confirmed')
             AND NOT (return_date < %s OR pickup_date > %s)
           LIMIT 1""",
        (car_id, pickup_date, return_date),
    )
    return conflict is None


def make_booking_code():
    return "BK" + secrets.token_hex(3).upper()


@app.context_processor
def inject_common_values():
    return {
        "current_user": session.get("user_name"),
        "is_admin": bool(session.get("admin_id")),
        "today": date.today().isoformat(),
    }


@app.route("/")
def home():
    cars = fetch_all("SELECT * FROM cars WHERE is_active = 1 ORDER BY id LIMIT 5")
    return render_template("home.html", cars=cars)


@app.route("/cars")
def cars():
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    sql = "SELECT * FROM cars WHERE is_active = 1"
    params = []
    if search:
        sql += " AND (name LIKE %s OR make LIKE %s OR model LIKE %s OR category LIKE %s)"
        pattern = f"%{search}%"
        params.extend([pattern, pattern, pattern, pattern])
    if category:
        sql += " AND category = %s"
        params.append(category)
    sql += " ORDER BY id"
    car_list = fetch_all(sql, tuple(params))
    categories = fetch_all("SELECT DISTINCT category FROM cars WHERE is_active = 1 ORDER BY category")
    return render_template(
        "cars.html", cars=car_list, categories=categories,
        search=search, selected_category=category
    )


@app.route("/cars/<int:car_id>")
def car_detail(car_id):
    return render_template("car_detail.html", car=get_car(car_id))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        contact = request.form.get("contact", "").strip()
        password = request.form.get("password", "")
        if not name or not email or not password:
            flash("Name, email and password are required.", "danger")
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Enter a valid email address.", "danger")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
        else:
            try:
                execute(
                    "INSERT INTO users (name,email,password_hash,contact) VALUES (%s,%s,%s,%s)",
                    (name, email, generate_password_hash(password), contact),
                )
                flash("Registration successful. You can now log in.", "success")
                return redirect(url_for("login"))
            except Error as exc:
                if getattr(exc, "errno", None) == 1062:
                    flash("That email address is already registered.", "warning")
                else:
                    app.logger.exception("Registration failed")
                    flash("Could not complete registration. Check the database and try again.", "danger")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = fetch_one("SELECT * FROM users WHERE email = %s", (email,))
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            flash("Welcome back!", "success")
            next_url = request.args.get("next")
            if next_url and next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("my_bookings"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


@app.route("/book/<int:car_id>", methods=["GET", "POST"])
def book_car(car_id):
    car = get_car(car_id)
    user = None
    if session.get("user_id"):
        user = fetch_one("SELECT * FROM users WHERE id = %s", (session["user_id"],))

    if request.method == "POST":
        customer_name = request.form.get("customer_name", "").strip()
        address = request.form.get("address", "").strip()
        city = request.form.get("city", "").strip()
        country = request.form.get("country", "").strip()
        pincode = request.form.get("pincode", "").strip()
        gender = request.form.get("gender", "").strip()
        phone = request.form.get("phone", "").strip()
        pickup_location = request.form.get("pickup_location", "").strip()
        pickup_date_text = request.form.get("pickup_date", "")
        pickup_time_text = request.form.get("pickup_time", "")
        return_date_text = request.form.get("return_date", "")

        required = [customer_name, address, city, country, pincode, phone,
                    pickup_location, pickup_date_text, pickup_time_text, return_date_text]
        if not all(required):
            flash("Please complete all required fields.", "danger")
        elif not re.fullmatch(r"[0-9+()\- ]{7,20}", phone):
            flash("Enter a valid contact number.", "danger")
        else:
            try:
                pickup_date = datetime.strptime(pickup_date_text, "%Y-%m-%d").date()
                return_date = datetime.strptime(return_date_text, "%Y-%m-%d").date()
                pickup_time = datetime.strptime(pickup_time_text, "%H:%M").time()
                if pickup_date < date.today():
                    raise ValueError("Pickup date cannot be in the past.")
                if return_date < pickup_date:
                    raise ValueError("Return date must be on or after pickup date.")
                if not is_car_available(car_id, pickup_date, return_date):
                    raise ValueError("This car already has a booking for the selected dates.")

                code = make_booking_code()
                user_id = session.get("user_id")
                execute(
                    """INSERT INTO bookings
                    (booking_code,user_id,car_id,customer_name,address,city,country,pincode,
                     gender,phone,pickup_location,pickup_date,pickup_time,return_date)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (code, user_id, car_id, customer_name, address, city, country,
                     pincode, gender or None, phone, pickup_location, pickup_date,
                     pickup_time, return_date),
                )
                return redirect(url_for("checkout", booking_code=code))
            except ValueError as exc:
                flash(str(exc), "danger")
            except Error:
                app.logger.exception("Booking creation failed")
                flash("Could not save the booking. Please check the database and try again.", "danger")

    return render_template("booking.html", car=car, user=user)


@app.route("/checkout/<booking_code>", methods=["GET", "POST"])
def checkout(booking_code):
    booking = fetch_one(
        """SELECT b.*, c.name AS car_name, c.registration_no, c.category,
                  c.seats, c.rate_per_km
           FROM bookings b JOIN cars c ON c.id = b.car_id
           WHERE b.booking_code = %s""",
        (booking_code,),
    )
    if not booking:
        abort(404)
    if session.get("user_id") and booking.get("user_id") not in (None, session["user_id"]):
        abort(403)
    if request.method == "POST":
        return redirect(url_for("bank_selection", booking_code=booking_code))
    return render_template("checkout.html", booking=booking)


@app.route("/bank-selection/<booking_code>", methods=["GET", "POST"])
def bank_selection(booking_code):
    booking = fetch_one(
        "SELECT * FROM bookings WHERE booking_code = %s", (booking_code,)
    )
    if not booking:
        abort(404)
    if session.get("user_id") and booking.get("user_id") not in (None, session["user_id"]):
        abort(403)
    if request.method == "POST":
        bank = request.form.get("bank", "")
        if bank not in BANKS:
            flash("Please select one of the listed banks.", "danger")
        else:
            execute(
                "UPDATE bookings SET payment_bank = %s WHERE booking_code = %s",
                (bank, booking_code),
            )
            flash("Bank preference saved. This is a project demo; no money was charged.", "success")
            return redirect(url_for("booking_summary", booking_code=booking_code))
    return render_template("bank_selection.html", booking=booking, banks=BANKS)


@app.route("/booking-summary/<booking_code>")
def booking_summary(booking_code):
    booking = fetch_one(
        """SELECT b.*, c.name AS car_name, c.registration_no, c.category,
                  c.rate_per_km, c.seats
           FROM bookings b JOIN cars c ON c.id = b.car_id
           WHERE b.booking_code = %s""",
        (booking_code,),
    )
    if not booking:
        abort(404)
    if session.get("user_id") and booking.get("user_id") not in (None, session["user_id"]):
        abort(403)
    return render_template("booking_summary.html", booking=booking)


@app.route("/my-bookings")
@login_required
def my_bookings():
    booking_list = fetch_all(
        """SELECT b.*, c.name AS car_name FROM bookings b
           JOIN cars c ON c.id = b.car_id
           WHERE b.user_id = %s ORDER BY b.created_at DESC""",
        (session["user_id"],),
    )
    return render_template("my_bookings.html", bookings=booking_list)


@app.route("/cancel-my-booking/<booking_code>", methods=["POST"])
@login_required
def cancel_my_booking(booking_code):
    booking = fetch_one(
        "SELECT * FROM bookings WHERE booking_code = %s AND user_id = %s",
        (booking_code, session["user_id"]),
    )
    if not booking:
        abort(404)
    if booking["status"] != "Pending":
        flash("Only pending bookings can be cancelled by the customer.", "warning")
    else:
        execute("UPDATE bookings SET status = 'Cancelled' WHERE id = %s", (booking["id"],))
        flash("Booking cancelled.", "success")
    return redirect(url_for("my_bookings"))


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/feedback", methods=["GET", "POST"])
def feedback():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()
        if not name or not message:
            flash("Name and feedback message are required.", "danger")
        else:
            execute(
                "INSERT INTO feedback (customer_name,email,message) VALUES (%s,%s,%s)",
                (name, email or None, message),
            )
            flash("Thank you for your feedback.", "success")
            return redirect(url_for("feedback"))
    return render_template("feedback.html")


# ------------------------------- Admin area -------------------------------

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        admin = fetch_one("SELECT * FROM admins WHERE email = %s", (email,))
        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_email"] = admin["email"]
            flash("Admin login successful.", "success")
            return redirect(url_for("admin_dashboard"))
        flash("Invalid admin email or password.", "danger")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    flash("Admin session ended.", "info")
    return redirect(url_for("home"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    stats = {
        "cars": fetch_one("SELECT COUNT(*) AS total FROM cars WHERE is_active = 1")["total"],
        "bookings": fetch_one("SELECT COUNT(*) AS total FROM bookings")["total"],
        "pending": fetch_one("SELECT COUNT(*) AS total FROM bookings WHERE status='Pending'")["total"],
        "customers": fetch_one("SELECT COUNT(*) AS total FROM users")["total"],
    }
    latest = fetch_all(
        """SELECT b.*, c.name AS car_name FROM bookings b
           JOIN cars c ON c.id = b.car_id ORDER BY b.created_at DESC LIMIT 8"""
    )
    return render_template("admin_dashboard.html", stats=stats, bookings=latest)


def validate_car_form(form, existing_id=None):
    values = {
        "name": form.get("name", "").strip(),
        "make": form.get("make", "").strip(),
        "model": form.get("model", "").strip(),
        "category": form.get("category", "").strip(),
        "registration_no": form.get("registration_no", "").strip().upper(),
        "seats": form.get("seats", "5").strip(),
        "ac_supported": 1 if form.get("ac_supported") == "on" else 0,
        "rate_per_km": form.get("rate_per_km", "").strip(),
        "features": form.get("features", "").strip(),
        "image_url": form.get("image_url", "").strip() or None,
    }
    if not all(values[k] for k in ("name", "make", "model", "category", "registration_no", "seats", "rate_per_km")):
        raise ValueError("Please complete all required car fields.")
    try:
        values["seats"] = int(values["seats"])
        values["rate_per_km"] = float(values["rate_per_km"])
    except ValueError:
        raise ValueError("Seats must be a whole number and rate per km must be numeric.")
    if not 1 <= values["seats"] <= 20 or values["rate_per_km"] < 0:
        raise ValueError("Enter a valid seat count and non-negative rate.")
    return values


@app.route("/admin/cars")
@admin_required
def admin_cars():
    car_list = fetch_all("SELECT * FROM cars ORDER BY is_active DESC, id DESC")
    return render_template("admin_cars.html", cars=car_list)


@app.route("/admin/cars/add", methods=["GET", "POST"])
@admin_required
def admin_add_car():
    if request.method == "POST":
        try:
            values = validate_car_form(request.form)
            execute(
                """INSERT INTO cars
                (name,make,model,category,registration_no,seats,ac_supported,
                 rate_per_km,features,image_url)
                VALUES (%(name)s,%(make)s,%(model)s,%(category)s,%(registration_no)s,
                        %(seats)s,%(ac_supported)s,%(rate_per_km)s,%(features)s,%(image_url)s)""",
                values,
            )
            flash("Car added to the catalogue.", "success")
            return redirect(url_for("admin_cars"))
        except ValueError as exc:
            flash(str(exc), "danger")
        except Error:
            app.logger.exception("Could not add car")
            flash("Could not add car. Registration number may already exist.", "danger")
    return render_template("car_form.html", car=None, heading="Add car")


@app.route("/admin/cars/<int:car_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_edit_car(car_id):
    car = fetch_one("SELECT * FROM cars WHERE id = %s", (car_id,))
    if not car:
        abort(404)
    if request.method == "POST":
        try:
            values = validate_car_form(request.form, car_id)
            values["id"] = car_id
            execute(
                """UPDATE cars SET name=%(name)s,make=%(make)s,model=%(model)s,
                   category=%(category)s,registration_no=%(registration_no)s,
                   seats=%(seats)s,ac_supported=%(ac_supported)s,rate_per_km=%(rate_per_km)s,
                   features=%(features)s,image_url=%(image_url)s WHERE id=%(id)s""",
                values,
            )
            flash("Car details updated.", "success")
            return redirect(url_for("admin_cars"))
        except ValueError as exc:
            flash(str(exc), "danger")
        except Error:
            app.logger.exception("Could not update car")
            flash("Could not update car. Registration number may already exist.", "danger")
    return render_template("car_form.html", car=car, heading="Edit car")


@app.route("/admin/cars/<int:car_id>/deactivate", methods=["POST"])
@admin_required
def admin_deactivate_car(car_id):
    execute("UPDATE cars SET is_active = 0 WHERE id = %s", (car_id,))
    flash("Car removed from the public catalogue. Existing booking history is retained.", "success")
    return redirect(url_for("admin_cars"))


@app.route("/admin/bookings")
@admin_required
def admin_bookings():
    booking_list = fetch_all(
        """SELECT b.*, c.name AS car_name FROM bookings b
           JOIN cars c ON c.id=b.car_id ORDER BY b.created_at DESC"""
    )
    return render_template("admin_bookings.html", bookings=booking_list)


@app.route("/admin/bookings/<int:booking_id>/status", methods=["POST"])
@admin_required
def admin_booking_status(booking_id):
    status = request.form.get("status", "")
    if status not in ("Pending", "Confirmed", "Cancelled"):
        abort(400)
    execute("UPDATE bookings SET status = %s WHERE id = %s", (status, booking_id))
    flash("Booking status updated.", "success")
    return redirect(request.referrer or url_for("admin_bookings"))


@app.route("/admin/feedback")
@admin_required
def admin_feedback():
    messages = fetch_all("SELECT * FROM feedback ORDER BY created_at DESC")
    return render_template("admin_feedback.html", messages=messages)


@app.errorhandler(404)
def not_found(_error):
    return render_template("error.html", code=404, message="The page you requested was not found."), 404


@app.errorhandler(403)
def forbidden(_error):
    return render_template("error.html", code=403, message="You do not have permission to view this page."), 403


@app.errorhandler(500)
def server_error(_error):
    return render_template(
        "error.html", code=500,
        message="Something went wrong. Check the terminal for the server error details."
    ), 500


if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(host="127.0.0.1", port=5000, debug=debug)
