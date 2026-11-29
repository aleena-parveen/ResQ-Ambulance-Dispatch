import os
from dotenv import load_dotenv

load_dotenv()
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
    
)
from distance import get_coordinates, get_road_distance
from werkzeug.security import generate_password_hash, check_password_hash
from database import create_connection
from distance import get_coordinates, get_road_distance
app = Flask(__name__)
print("APP LOCATION:", app.root_path)
print("TEMPLATE PATH:", app.jinja_loader.searchpath)
print("TEMPLATE PATH:", app.jinja_loader.searchpath)
app.config["TEMPLATES_AUTO_RELOAD"] = True

# ADMIN LOGIN
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")

app.secret_key = os.getenv("SECRET_KEY")


# ADMIN LOGIN PAGE
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    error = None

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session.clear()
            session["admin_logged_in"] = True
            return redirect(url_for("home"))

        error = "Invalid username or password"

    return render_template("admin_login.html", error=error)


# ADMIN DASHBOARD
@app.route("/")
def home():

    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    connection = create_connection()

    if connection is None:
        return "Database connection failed."

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT COUNT(*) AS total_requests,
            COALESCE(SUM(request_status = 'Pending'), 0) AS pending_requests,
            COALESCE(SUM(request_status = 'Assigned'), 0) AS assigned_requests
            FROM emergency_requests
        """)
        request_stats = cursor.fetchone()

        cursor.execute("""
            SELECT COUNT(*) AS total_ambulances,
            COALESCE(SUM(status = 'Available'), 0) AS available_ambulances
            FROM ambulances
        """)
        ambulance_stats = cursor.fetchone()

        cursor.execute("""
            SELECT COUNT(*) AS total_hospitals,
            COALESCE(SUM(available_beds), 0) AS available_beds
            FROM hospitals
        """)
        hospital_stats = cursor.fetchone()

        cursor.execute("""
            SELECT hospital_id, hospital_name, address,
                   contact, available_beds
            FROM hospitals
            ORDER BY hospital_id DESC
        """)
        hospital_list = cursor.fetchall()

        cursor.execute("""
            SELECT er.request_id, p.patient_name, er.pickup_location,
            er.emergency_type, er.severity, er.request_status,
            er.request_time, er.trip_distance_km, er.estimated_cost,
            a.vehicle_number
            FROM emergency_requests er
            JOIN patients p ON er.patient_id = p.patient_id
            LEFT JOIN ambulances a ON er.ambulance_id = a.ambulance_id
            ORDER BY er.request_time DESC LIMIT 10
        """)
        recent_requests = cursor.fetchall()

        cursor.execute("""
            SELECT vehicle_number, driver_name, status, current_location
            FROM ambulances
            ORDER BY ambulance_id DESC LIMIT 6
        """)
        ambulance_list = cursor.fetchall()
        print("AVAILABLE AMBULANCES:", ambulance_list)
        return render_template(
            "index.html",
            request_stats=request_stats,
            ambulance_stats=ambulance_stats,
            hospital_stats=hospital_stats,
            hospital_list=hospital_list,
            recent_requests=recent_requests,
            ambulance_list=ambulance_list
        )

    finally:
        cursor.close()
        connection.close()


# EMERGENCY HISTORY
@app.route("/emergency-history")
def emergency_history():

    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    connection = create_connection()

    if connection is None:
        return "Database connection failed."

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT er.request_id, p.patient_name,
                   er.pickup_location, er.emergency_type,
                   er.severity, er.request_status,
                   er.request_time, er.trip_distance_km,
                   er.estimated_cost
            FROM emergency_requests er
            JOIN patients p ON er.patient_id = p.patient_id
            ORDER BY er.request_time DESC
        """)

        history_list = cursor.fetchall()

        return render_template(
            "emergency_history.html",
            history_list=history_list
        )

    finally:
        cursor.close()
        connection.close()


# REPORTS DASHBOARD
@app.route("/reports")
def reports():

    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    connection = create_connection()

    if connection is None:
        return "Database connection failed."

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                COUNT(*) AS total_requests,
                COALESCE(SUM(request_status = 'Pending'), 0) AS pending_requests,
                COALESCE(SUM(request_status = 'Assigned'), 0) AS assigned_requests,
                COALESCE(SUM(estimated_cost), 0) AS total_cost
            FROM emergency_requests
        """)
        request_stats = cursor.fetchone()

        cursor.execute("""
            SELECT
                COUNT(*) AS total_ambulances,
                COALESCE(SUM(status = 'Available'), 0) AS available_ambulances
            FROM ambulances
        """)
        ambulance_stats = cursor.fetchone()

        cursor.execute("""
            SELECT
                COUNT(*) AS total_hospitals,
                COALESCE(SUM(available_beds), 0) AS available_beds
            FROM hospitals
        """)
        hospital_stats = cursor.fetchone()

        cursor.execute("""
            SELECT severity, COUNT(*) AS total
            FROM emergency_requests
            GROUP BY severity
        """)
        severity_stats = cursor.fetchall()

        return render_template(
            "reports.html",
            request_stats=request_stats,
            ambulance_stats=ambulance_stats,
            hospital_stats=hospital_stats,
            severity_stats=severity_stats
        )

    finally:
        cursor.close()
        connection.close()


# USER REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":
        name = request.form["name"].strip()
        age = request.form["age"]
        contact = request.form["contact"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not name or not contact or not email:
            flash("Please fill in all the fields.")
            return redirect(url_for("register"))

        if not age.isdigit() or int(age) < 1:
            flash("Please enter a valid age.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        connection = create_connection()

        if connection is None:
            return "Database connection failed."

        cursor = connection.cursor()

        try:
            password_hash = generate_password_hash(password)

            cursor.execute("""
                INSERT INTO patients (patient_name, age, contact)
                VALUES (%s, %s, %s)
            """, (name, int(age), contact))

            patient_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO users (patient_id, email, password_hash)
                VALUES (%s, %s, %s)
            """, (patient_id, email, password_hash))

            connection.commit()

            flash("Registration successful! Please log in.")
            return redirect(url_for("login"))

        except Exception:
            connection.rollback()
            flash("Registration failed. This email may already be registered.")
            return redirect(url_for("register"))

        finally:
            cursor.close()
            connection.close()

    return render_template("register.html")


# USER LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        connection = create_connection()

        if connection is None:
            return "Database connection failed."

        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute("""
                SELECT users.user_id, users.patient_id,
                       users.password_hash, patients.patient_name
                FROM users
                JOIN patients ON users.patient_id = patients.patient_id
                WHERE users.email = %s
            """, (email,))

            user = cursor.fetchone()

            if user and check_password_hash(
                user["password_hash"], password
            ):
                session.clear()
                session["user_id"] = user["user_id"]
                session["patient_id"] = user["patient_id"]
                session["patient_name"] = user["patient_name"]

                return redirect(url_for("user_dashboard"))

            flash("Incorrect email or password.")
            return redirect(url_for("login"))

        finally:
            cursor.close()
            connection.close()

    return render_template("login.html")


# USER DASHBOARD
@app.route("/user-dashboard")
def user_dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = create_connection()
    latest_request = None

    if connection is None:
        return "Database connection failed."

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT request_id, pickup_location, emergency_type,
                   severity, request_status, request_time,
                   trip_distance_km, estimated_cost
            FROM emergency_requests
            WHERE patient_id = %s
            ORDER BY request_time DESC
        """, (session["patient_id"],))

        requests_list = cursor.fetchall()

        if requests_list:
            latest_request = requests_list[0]

        return render_template(
            "user_dashboard.html",
            patient_name=session["patient_name"],
            latest_request=latest_request
        )

    finally:
        cursor.close()
        connection.close()



# AMBULANCE REQUEST
@app.route("/request-ambulance", methods=["GET", "POST"])
def request_ambulance():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        pickup_location = request.form["pickup_location"].strip()
        emergency_type = request.form["emergency_type"]
        severity = request.form["severity"]

        if not pickup_location:
            flash("Please enter a valid pickup location.")
            return redirect(url_for("request_ambulance"))

        # Convert pickup address into coordinates
        location = get_coordinates(
            pickup_location + ", Bengaluru, Karnataka, India"
        )

        if location is None:
            flash("Unable to find this location. Please enter a clearer address.")
            return redirect(url_for("request_ambulance"))

        pickup_latitude, pickup_longitude = location

        connection = create_connection()

        if connection is None:
            return "Database connection failed."

        cursor = connection.cursor()

        try:
            cursor.execute("""
                INSERT INTO emergency_requests
                (
                    patient_id,
                    pickup_location,
                    pickup_latitude,
                    pickup_longitude,
                    emergency_type,
                    severity,
                    request_status,
                    trip_distance_km,
                    estimated_cost
                )
                VALUES (%s, %s, %s, %s, %s, %s, 'Pending', 0, 0)
            """, (
                session["patient_id"],
                pickup_location,
                pickup_latitude,
                pickup_longitude,
                emergency_type,
                severity
            ))

            connection.commit()

            flash("Your ambulance request has been submitted!")
            return redirect(url_for("my_requests"))

        except Exception as e:
            connection.rollback()
            print("Request error:", e)
            flash("Unable to submit your request. Please try again.")
            return redirect(url_for("request_ambulance"))

        finally:
            cursor.close()
            connection.close()

    return render_template("request_ambulance.html")

# MY EMERGENCY REQUESTS
@app.route("/my-requests")
def my_requests():

    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = create_connection()

    if connection is None:
        return "Database connection failed."

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                er.request_id,
                er.pickup_location,
                er.emergency_type,
                er.severity,
                er.request_status,
                er.request_time,
                er.trip_distance_km,
                er.estimated_cost,
                a.vehicle_number,
                h.hospital_name
            FROM emergency_requests er
            LEFT JOIN ambulances a
                ON er.ambulance_id = a.ambulance_id
            LEFT JOIN hospitals h
                ON er.hospital_id = h.hospital_id
            WHERE er.patient_id = %s
            ORDER BY er.request_time DESC
        """, (session["patient_id"],))

        requests_list = cursor.fetchall()
        print("MY REQUESTS DATA:", requests_list)

        return render_template(
            "my_requests.html",
            requests_list=requests_list
        )

    finally:
        cursor.close()
        connection.close()


# HOSPITAL INFORMATION FOR PATIENTS
@app.route("/hospitals")
def hospital_information():

    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = create_connection()

    if connection is None:
        return "Database connection failed."

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                er.request_id,
                er.pickup_location,
                er.emergency_type,
                er.severity,
                er.request_status,
                er.request_time,
                er.trip_distance_km,
                er.estimated_cost,
                a.vehicle_number,
                h.hospital_name
            FROM emergency_requests er
            LEFT JOIN ambulances a
                ON er.ambulance_id = a.ambulance_id
            LEFT JOIN hospitals h
                ON er.hospital_id = h.hospital_id
            WHERE er.patient_id = %s
            ORDER BY er.request_time DESC
        """, (session["patient_id"],))

        hospitals_list = cursor.fetchall()

        return render_template(
            "hospitals.html",
            hospitals_list=hospitals_list
        )

    finally:
        cursor.close()
        connection.close()


# ADMIN HOSPITAL MANAGEMENT
@app.route("/admin-hospitals")
def admin_hospitals():

    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    connection = create_connection()

    if connection is None:
        return "Database connection failed."

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT *
            FROM hospitals
            ORDER BY hospital_id DESC
        """)

        hospital_list = cursor.fetchall()

        return render_template(
            "admin_hospitals.html",
            hospital_list=hospital_list
        )

    except Exception as e:
        print("HOSPITAL MANAGEMENT ERROR:", e)
        return f"Hospital Management Error: {e}"

    finally:
        cursor.close()
        connection.close()


# ADD NEW HOSPITAL
@app.route("/add-hospital", methods=["POST"])
def add_hospital():

    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    hospital_name = request.form.get("hospital_name", "").strip()
    address = request.form.get("address", "").strip()
    contact = request.form.get("contact", "").strip()
    beds = request.form.get("available_beds", "").strip()

    if not all([hospital_name, address, contact, beds]):
        flash("Please fill all hospital details.")
        return redirect(url_for("admin_hospitals"))

    try:
        available_beds = int(beds)

        if available_beds < 0:
            raise ValueError

    except ValueError:
        flash("Please enter a valid number of beds.")
        return redirect(url_for("admin_hospitals"))

    connection = create_connection()

    if connection is None:
        return "Database connection failed."

    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO hospitals
            (hospital_name, address, contact, available_beds)
            VALUES (%s, %s, %s, %s)
        """, (
            hospital_name,
            address,
            contact,
            available_beds
        ))

        connection.commit()
        flash("Hospital added successfully!")

    except Exception as e:
        connection.rollback()
        print("HOSPITAL ADDITION ERROR:", e)
        flash("Could not add hospital.")

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("admin_hospitals"))

# USER LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# MY PROFILE
@app.route("/my-profile")
def my_profile():

    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = create_connection()

    if connection is None:
        return "Database connection failed."

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT p.patient_id, p.patient_name, p.age,
                   p.contact, u.email
            FROM patients p
            JOIN users u ON p.patient_id = u.patient_id
            WHERE p.patient_id = %s
        """, (session["patient_id"],))

        profile = cursor.fetchone()

        return render_template(
            "my_profile.html",
            profile=profile
        )

    except Exception as e:
        print("PROFILE ERROR:", repr(e))
        return f"Profile Error: {e}"

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


# ADMIN AMBULANCE MANAGEMENT
@app.route("/admin-ambulances")
def admin_ambulances():

    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    connection = create_connection()

    if connection is None:
        return "Database connection failed."

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT ambulance_id, vehicle_number, driver_name,
                   contact, current_location, status
            FROM ambulances
            ORDER BY ambulance_id DESC
        """)

        ambulance_list = cursor.fetchall()

        print("AMBULANCE DATA:", ambulance_list)

        return render_template(
            "admin_ambulances.html",
            ambulance_list=ambulance_list
        )

    except Exception as e:
        print("AMBULANCE MANAGEMENT ERROR:", repr(e))
        return f"Ambulance Management Error: {e}"

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()

# ADD NEW AMBULANCE
@app.route("/add-ambulance", methods=["POST"])
def add_ambulance():

    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    vehicle_number = request.form.get("vehicle_number", "").strip()
    driver_name = request.form.get("driver_name", "").strip()
    contact = request.form.get("contact", "").strip()
    current_location = request.form.get("current_location", "").strip()

    if not all([vehicle_number, driver_name, contact, current_location]):
        flash("Please fill all ambulance details.")
        return redirect(url_for("admin_ambulances"))

    connection = create_connection()

    if connection is None:
        return "Database connection failed."

    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO ambulances
            (vehicle_number, driver_name, contact,
             current_location, status)
            VALUES (%s, %s, %s, %s, 'Available')
        """, (
            vehicle_number,
            driver_name,
            contact,
            current_location
        ))

        connection.commit()
        flash("New ambulance added successfully!")

    except Exception as e:
        connection.rollback()
        print("AMBULANCE ADDITION ERROR:", e)
        flash("Could not add ambulance. Check the details.")

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("admin_ambulances"))



# ADMIN EMERGENCY REQUESTS
@app.route("/admin-requests")
def admin_requests():

    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    connection = create_connection()

    if connection is None:
        return "Database connection failed."

    cursor = connection.cursor(dictionary=True)

    try:
        # Fetch all emergency requests
        cursor.execute("""
            SELECT
                er.request_id,
                er.pickup_latitude,
                er.pickup_longitude,
                p.patient_name,
                er.pickup_location,
                er.emergency_type,
                er.severity,
                er.trip_distance_km,
                er.estimated_cost,
                er.request_status,
                er.request_time,
                a.vehicle_number,
                h.hospital_name
                
            FROM emergency_requests er
            JOIN patients p
                ON er.patient_id = p.patient_id
            LEFT JOIN ambulances a
                ON er.ambulance_id = a.ambulance_id
            LEFT JOIN hospitals h
                ON er.hospital_id = h.hospital_id
            WHERE er.request_status = 'Pending'
                OR COALESCE(er.estimated_cost, 0) > 0
            ORDER BY er.request_time DESC
        """)

        request_list = cursor.fetchall()

        # Fetch available ambulances with coordinates
        cursor.execute("""
            SELECT
                ambulance_id,
                vehicle_number,
                driver_name,
                latitude,
                longitude
            FROM ambulances
            WHERE LOWER(TRIM(status)) = 'available'
            ORDER BY ambulance_id
        """)

        ambulance_list = cursor.fetchall()

        # Fetch hospitals with available beds
        cursor.execute("""
            SELECT hospital_id, hospital_name, available_beds
            FROM hospitals
            WHERE available_beds > 0
            ORDER BY hospital_name
        """)

        hospital_list = cursor.fetchall()

        # Calculate recommendations for each pending request
        for emergency in request_list:

            emergency["recommended_ambulances"] = []

            if emergency["request_status"] != "Pending":
                continue

            if emergency["pickup_latitude"] is None or emergency["pickup_longitude"] is None:
                continue

            for ambulance in ambulance_list:

                if ambulance["latitude"] is None or ambulance["longitude"] is None:
                    continue

                route = get_road_distance(
                    float(ambulance["latitude"]),
                    float(ambulance["longitude"]),
                    float(emergency["pickup_latitude"]),
                    float(emergency["pickup_longitude"])
                )

                emergency["recommended_ambulances"].append({
                    "ambulance_id": ambulance["ambulance_id"],
                    "vehicle_number": ambulance["vehicle_number"],
                    "driver_name": ambulance["driver_name"],
                    "distance_km": route["distance_km"] if route else None,
                    "duration_minutes": route["duration_minutes"] if route else None
                })

            emergency["recommended_ambulances"].sort(
                key=lambda item: item["distance_km"]
                if item["distance_km"] is not None else float("inf")
            )

    except Exception as e:
        print("Admin requests error:", e)
        return "Unable to load emergency requests."

    finally:
        cursor.close()
        connection.close()
    return render_template(
        "admin_requests.html",
        request_list=request_list,
        ambulance_list=ambulance_list,
        hospital_list=hospital_list
    )

# ASSIGN AMBULANCE AND HOSPITAL
@app.route("/assign-emergency", methods=["POST"])
def assign_emergency():

    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    request_id = request.form.get("request_id")
    ambulance_id = request.form.get("ambulance_id")
    hospital_id = request.form.get("hospital_id")

    if not all([request_id, ambulance_id, hospital_id]):
        flash("Please select both an ambulance and a hospital.")
        return redirect(url_for("admin_requests"))

    connection = create_connection()

    if connection is None:
        return "Database connection failed."

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        # Check emergency request and get pickup coordinates
        cursor.execute("""
            SELECT
                request_id,
                request_status,
                pickup_latitude,
                pickup_longitude
            FROM emergency_requests
            WHERE request_id = %s
            FOR UPDATE
        """, (request_id,))

        emergency = cursor.fetchone()

        if not emergency or emergency["request_status"] != "Pending":
            raise Exception("This request is no longer pending.")

        # Check ambulance availability
        cursor.execute("""
            SELECT ambulance_id
            FROM ambulances
            WHERE ambulance_id = %s
            AND status = 'Available'
            FOR UPDATE
        """, (ambulance_id,))

        ambulance = cursor.fetchone()

        if not ambulance:
            raise Exception("Selected ambulance is not available.")

        # Check hospital availability and get its coordinates
        cursor.execute("""
            SELECT
                hospital_id,
                available_beds,
                latitude,
                longitude
            FROM hospitals
            WHERE hospital_id = %s
            AND available_beds > 0
            FOR UPDATE
        """, (hospital_id,))

        hospital = cursor.fetchone()

        if not hospital:
            raise Exception("Selected hospital has no available beds.")

        # Check that pickup and hospital coordinates exist
        if (
            emergency["pickup_latitude"] is None
            or emergency["pickup_longitude"] is None
        ):
            raise Exception("Pickup coordinates are missing. Please submit the request again.")

        if hospital["latitude"] is None or hospital["longitude"] is None:
            raise Exception("This hospital's coordinates are missing. Please update its location.")

        # Calculate road distance from patient pickup to selected hospital
        route = get_road_distance(
            float(emergency["pickup_latitude"]),
            float(emergency["pickup_longitude"]),
            float(hospital["latitude"]),
            float(hospital["longitude"])
        )

        if route is None:
            raise Exception("Could not calculate the hospital route. Please try again.")

        trip_distance_km = route["distance_km"]
        estimated_cost = round(trip_distance_km * 15, 2)

        # Assign ambulance, hospital, distance, and estimated fare
        cursor.execute("""
            UPDATE emergency_requests
            SET ambulance_id = %s,
                hospital_id = %s,
                request_status = 'Assigned',
                trip_distance_km = %s,
                estimated_cost = %s
            WHERE request_id = %s
        """, (
            ambulance_id,
            hospital_id,
            trip_distance_km,
            estimated_cost,
            request_id
        ))

        # Mark ambulance as assigned
        cursor.execute("""
            UPDATE ambulances
            SET status = 'Assigned'
            WHERE ambulance_id = %s
        """, (ambulance_id,))

        # Reserve one hospital bed
        cursor.execute("""
            UPDATE hospitals
            SET available_beds = available_beds - 1
            WHERE hospital_id = %s
        """, (hospital_id,))

        connection.commit()

        flash(
            f"Ambulance and hospital assigned. "
            f"Hospital distance: {trip_distance_km} km. "
            f"Estimated fare: ₹{estimated_cost}."
        )

    except Exception as e:
        connection.rollback()
        print("Assignment error:", e)
        flash(str(e))

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("admin_requests"))

# ADMIN LOGOUT
@app.route("/admin-logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


if __name__ == "__main__":
    app.run(debug=False)
