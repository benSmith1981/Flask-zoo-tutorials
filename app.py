
import os
import sqlite3

from flask import (
    Flask,
    render_template,
    redirect,
    request,
    url_for,
    session,
    flash
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from dotenv import load_dotenv


# --------------------------------------------------
# Flask setup
# --------------------------------------------------

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv(
    "SECRET_KEY",
    "classroom-development-key"
)

DATABASE = os.getenv("DATABASE", "database.db")


# --------------------------------------------------
# Database helper
# --------------------------------------------------

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# --------------------------------------------------
# Home page
# --------------------------------------------------

@app.route("/")
def index():
    greeting = "Year 2 T-Level"
    return render_template("index.html", greeting=greeting)


# --------------------------------------------------
# About
# --------------------------------------------------

@app.route("/about")
def about():
    return render_template("about.html")


# --------------------------------------------------
# Contact
# --------------------------------------------------

@app.route("/contact", methods=["GET", "POST"])
def contact():

    if request.method == "POST":

        name = request.form.get("name", "")
        email = request.form.get("email", "")
        message = request.form.get("message", "")

        return render_template(
            "contact.html",
            name=name,
            email=email,
            message=message
        )

    return render_template("contact.html")


# --------------------------------------------------
# Register
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not username or not email or not password:
            return render_template(
                "register.html",
                error="Please complete all fields."
            )

        password_hash = generate_password_hash(password)

        conn = get_db_connection()
        c = conn.cursor()

        c.execute(
            "SELECT username FROM users WHERE username = ?",
            (username,)
        )

        user = c.fetchone()

        if user:
            conn.close()

            return render_template(
                "register.html",
                error=f"{username} already exists."
            )

        c.execute(
            """
            INSERT INTO users (username, email, password)
            VALUES (?, ?, ?)
            """,
            (username, email, password_hash)
        )

        conn.commit()
        conn.close()

        return redirect(url_for("login"))

    return render_template("register.html")


# --------------------------------------------------
# Login
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db_connection()
        c = conn.cursor()

        c.execute(
            """
            SELECT username, password
            FROM users
            WHERE username = ?
            """,
            (username,)
        )

        user = c.fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):

            session["username"] = user["username"]

            return redirect(url_for("index"))

        return render_template(
            "login.html",
            error="Login details not recognised."
        )

    return render_template("login.html")


# --------------------------------------------------
# Booking
# --------------------------------------------------

@app.route("/booking", methods=["GET", "POST"])
def booking():

    conn = get_db_connection()

    c = conn.cursor()

    c.execute("SELECT * FROM TicketTypes")

    tickets = c.fetchall()

    conn.close()

    if request.method == "POST":

        booking_items = []
        grand_total = 0

        for ticket in tickets:

            ticket_id = ticket["ticket_id"]

            quantity_text = request.form.get(
                f"quantity_{ticket_id}",
                "0"
            )

            try:
                quantity = int(quantity_text)

            except ValueError:

                flash("Please enter a valid ticket quantity.")

                return redirect(url_for("booking"))

            if quantity < 0 or quantity > 20:

                flash(
                    "Each ticket quantity must be between 0 and 20."
                )

                return redirect(url_for("booking"))

            if quantity > 0:

                price = float(ticket["price"])

                line_total = price * quantity

                booking_items.append({
                    "ticket_id": ticket_id,
                    "ticket_name": ticket["ticket_name"],
                    "quantity": quantity,
                    "unit_price": price,
                    "total_price": line_total
                })

                grand_total += line_total

        if not booking_items:

            flash("Please select at least one ticket.")

            return redirect(url_for("booking"))

        # Store the booking in the session
        session["booking_items"] = booking_items
        session["grand_total"] = round(grand_total, 2)

        # IMPORTANT:
        # booking_summary has no booking_id parameter
        return redirect(url_for("booking_summary"))

    return render_template(
        "booking.html",
        tickets=tickets
    )


# --------------------------------------------------
# Booking summary
# --------------------------------------------------

@app.route("/booking-summary")
def booking_summary():

    booking_items = session.get("booking_items", [])
    grand_total = session.get("grand_total", 0)

    if not booking_items:

        flash("Please select your tickets first.")

        return redirect(url_for("booking"))

    return render_template(
        "booking_summary.html",
        booking_items=booking_items,
        grand_total=grand_total
    )


# --------------------------------------------------
# Demo payment
# --------------------------------------------------

@app.route("/pay", methods=["POST"])
def pay():

    booking_items = session.get("booking_items", [])
    grand_total = session.get("grand_total", 0)

    if not booking_items:

        flash("There is no booking to pay for.")

        return redirect(url_for("booking"))

    # This is a classroom payment simulation.
    # It does NOT process a real payment.

    session["payment_status"] = "Paid"

    return render_template(
        "confirmation.html",
        booking_id="Demo booking",
        grand_total=grand_total
    )


# --------------------------------------------------
# Logout
# --------------------------------------------------

@app.route("/logout")
def logout():

    session.pop("username", None)

    return redirect(url_for("index"))


# --------------------------------------------------
# Education page
# --------------------------------------------------

@app.route("/education")
def education():
    return render_template("education.html")


# --------------------------------------------------
# Create database
# --------------------------------------------------

def createdb():

    conn = get_db_connection()

    c = conn.cursor()

    # Users table
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            email TEXT,
            password TEXT
        )
    """)

    # Ticket types table
    c.execute("""
        CREATE TABLE IF NOT EXISTS TicketTypes (
            ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_name TEXT NOT NULL,
            price REAL NOT NULL
        )
    """)

    # Bookings table retained for future database booking work
    c.execute("""
        CREATE TABLE IF NOT EXISTS Bookings (
            booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            ticket_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            total_price REAL NOT NULL,
            booking_date TEXT DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'Pending',

            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (ticket_id)
                REFERENCES TicketTypes(ticket_id)
        )
    """)

    # Add ticket types if they do not already exist
    c.execute("""
        INSERT OR IGNORE INTO TicketTypes
        (ticket_id, ticket_name, price)
        VALUES
        (1, 'Adult', 18.00),
        (2, 'Child', 12.00),
        (3, 'Student', 14.00)
    """)

    conn.commit()
    conn.close()


# --------------------------------------------------
# Run application
# --------------------------------------------------
if __name__ == "__main__":
    createdb()
    app.run(debug=True)