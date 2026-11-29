
import tkinter as tk
from tkinter import ttk, messagebox
from database import create_connection
from mysql.connector import Error


def open_patient_request(root):

    window = tk.Toplevel(root)
    window.title("Patient Emergency Request")
    window.geometry("650x650")
    window.configure(bg="#EAF2F8")
    window.resizable(False, False)

    # Heading
    tk.Label(
        window,
        text="PATIENT EMERGENCY REQUEST",
        font=("Arial", 19, "bold"),
        bg="#183B63",
        fg="white",
        pady=18
    ).pack(fill="x")

    # Form frame
    form = tk.Frame(window, bg="#EAF2F8")
    form.pack(pady=25)

    entries = {}

    fields = [
        ("Patient Name", "name"),
        ("Age", "age"),
        ("Contact Number", "contact"),
        ("Pickup Location", "location")
    ]

    for label_text, key in fields:
        tk.Label(
            form,
            text=label_text,
            font=("Arial", 12),
            bg="#EAF2F8"
        ).pack(anchor="w", pady=(8, 3))

        entry = tk.Entry(form, font=("Arial", 12), width=42)
        entry.pack(ipady=5)
        entries[key] = entry

    # Emergency type
    tk.Label(
        form,
        text="Emergency Type",
        font=("Arial", 12),
        bg="#EAF2F8"
    ).pack(anchor="w", pady=(12, 3))

    emergency_type = ttk.Combobox(
        form,
        values=[
            "Accident",
            "Cardiac Emergency",
            "Breathing Difficulty",
            "General Medical Emergency",
            "Other"
        ],
        font=("Arial", 11),
        width=40,
        state="readonly"
    )
    emergency_type.pack(ipady=4)

    # Emergency severity
    tk.Label(
        form,
        text="Emergency Severity",
        font=("Arial", 12),
        bg="#EAF2F8"
    ).pack(anchor="w", pady=(12, 3))

    severity = ttk.Combobox(
        form,
        values=["Critical", "High", "Moderate", "Low"],
        font=("Arial", 11),
        width=40,
        state="readonly"
    )
    severity.pack(ipady=4)

    def submit_request():

        data = {
            key: entry.get().strip()
            for key, entry in entries.items()
        }

        if any(not value for value in data.values()):
            messagebox.showwarning(
                "Missing Information",
                "Please fill in all patient details."
            )
            return

        if not data["age"].isdigit() or not 1 <= int(data["age"]) <= 120:
            messagebox.showwarning(
                "Invalid Age",
                "Please enter a valid age."
            )
            return

        if not data["contact"].isdigit() or len(data["contact"]) != 10:
            messagebox.showwarning(
                "Invalid Contact",
                "Please enter a 10-digit contact number."
            )
            return

        if not emergency_type.get() or not severity.get():
            messagebox.showwarning(
                "Missing Information",
                "Please select emergency type and severity."
            )
            return

        connection = None
        cursor = None

        try:
            connection = create_connection()

            if connection is None or not connection.is_connected():
                messagebox.showerror(
                    "Database Error",
                    "Could not connect to the database."
                )
                return

            cursor = connection.cursor()

            # Save patient details
            patient_query = """
                INSERT INTO patients
                (patient_name, age, contact)
                VALUES (%s, %s, %s)
            """

            patient_values = (
                data["name"],
                int(data["age"]),
                data["contact"]
            )

            cursor.execute(patient_query, patient_values)

            patient_id = cursor.lastrowid

            # Save emergency request
            request_query = """
                INSERT INTO emergency_requests
                (patient_id, pickup_location, emergency_type, severity)
                VALUES (%s, %s, %s, %s)
            """

            request_values = (
                patient_id,
                data["location"],
                emergency_type.get(),
                severity.get()
            )

            cursor.execute(request_query, request_values)

            request_id = cursor.lastrowid

            connection.commit()

            messagebox.showinfo(
                "Request Saved Successfully",
                f"Patient details saved!\n\n"
                f"Patient ID: {patient_id}\n"
                f"Request ID: {request_id}\n"
                f"Status: Pending"
            )

            window.destroy()

        except Error as e:

            if connection and connection.is_connected():
                connection.rollback()

            messagebox.showerror(
                "Database Error",
                f"Could not save the request:\n{e}"
            )

        finally:

            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    # Submit button
    tk.Button(
        window,
        text="SUBMIT EMERGENCY REQUEST",
        font=("Arial", 13, "bold"),
        bg="#2874A6",
        fg="white",
        width=30,
        height=2,
        command=submit_request
    ).pack(pady=20)
