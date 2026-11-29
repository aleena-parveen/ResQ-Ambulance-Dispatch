
import tkinter as tk
from tkinter import ttk, messagebox
from database import create_connection
from mysql.connector import Error


def open_ambulance_management(root):

    window = tk.Toplevel(root)
    window.title("Ambulance Management")
    window.geometry("1050x650")
    window.configure(bg="#EAF2F8")

    # Heading
    tk.Label(
        window,
        text="AMBULANCE MANAGEMENT",
        font=("Arial", 20, "bold"),
        bg="#183B63",
        fg="white",
        pady=18
    ).pack(fill="x")

    # Table frame
    table_frame = tk.Frame(window, bg="#EAF2F8")
    table_frame.pack(pady=20, padx=15, fill="x")

    columns = (
        "ID", "Driver", "Contact",
        "Location", "Distance", "Status"
    )

    table = ttk.Treeview(
        table_frame,
        columns=columns,
        show="headings",
        height=8
    )

    for col in columns:
        table.heading(col, text=col)
        table.column(col, width=150, anchor="center")

    table.pack(fill="x")

    # Load ambulance records from database
    def refresh_table():

        for item in table.get_children():
            table.delete(item)

        connection = None
        cursor = None

        try:
            connection = create_connection()

            if connection is None:
                return

            cursor = connection.cursor()

            cursor.execute("""
                SELECT vehicle_number, driver_name, contact,
                       current_location, distance_km, status
                FROM ambulances
                ORDER BY ambulance_id
            """)

            records = cursor.fetchall()

            for ambulance in records:
                table.insert(
                    "",
                    "end",
                    values=(
                        ambulance[0],
                        ambulance[1],
                        ambulance[2],
                        ambulance[3],
                        str(ambulance[4]) + " km",
                        ambulance[5]
                    )
                )

        except Error as e:
            messagebox.showerror(
                "Database Error",
                str(e)
            )

        finally:
            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    refresh_table()

    # Add ambulance section
    form = tk.LabelFrame(
        window,
        text="Register New Ambulance",
        font=("Arial", 12, "bold"),
        bg="#EAF2F8",
        padx=15,
        pady=12
    )
    form.pack(padx=20, fill="x")

    entries = {}

    fields = [
        ("Ambulance ID", "id"),
        ("Driver Name", "driver"),
        ("Contact Number", "contact"),
        ("Current Location", "location"),
        ("Distance from Pickup (km)", "distance")
    ]

    for i, (label, key) in enumerate(fields):

        row = i // 3
        col = (i % 3) * 2

        tk.Label(
            form,
            text=label,
            bg="#EAF2F8"
        ).grid(
            row=row * 2,
            column=col,
            padx=8,
            pady=5
        )

        entry = tk.Entry(form, width=22)
        entry.grid(
            row=row * 2 + 1,
            column=col,
            padx=8,
            pady=5
        )

        entries[key] = entry

    # Register new ambulance
    def add_ambulance():

        data = {
            key: entry.get().strip()
            for key, entry in entries.items()
        }

        if any(not value for value in data.values()):
            messagebox.showwarning(
                "Missing Details",
                "Please fill in all fields."
            )
            return

        if not data["contact"].isdigit() or len(data["contact"]) != 10:
            messagebox.showwarning(
                "Invalid Contact",
                "Enter a valid 10-digit contact number."
            )
            return

        try:
            distance = float(data["distance"])

            if distance < 0:
                raise ValueError

        except ValueError:
            messagebox.showwarning(
                "Invalid Distance",
                "Enter a valid non-negative distance."
            )
            return

        connection = None
        cursor = None

        try:
            connection = create_connection()

            if connection is None:
                return

            cursor = connection.cursor()

            query = """
                INSERT INTO ambulances
                (vehicle_number, driver_name, contact,
                 current_location, distance_km, status)
                VALUES (%s, %s, %s, %s, %s, %s)
            """

            values = (
                data["id"],
                data["driver"],
                data["contact"],
                data["location"],
                distance,
                "Available"
            )

            cursor.execute(query, values)
            connection.commit()

            messagebox.showinfo(
                "Success",
                "Ambulance registered successfully!"
            )

            for entry in entries.values():
                entry.delete(0, tk.END)

            refresh_table()

        except Error as e:

            if connection and connection.is_connected():
                connection.rollback()

            if "1062" in str(e):
                messagebox.showwarning(
                    "Duplicate ID",
                    "This ambulance ID already exists."
                )
            else:
                messagebox.showerror(
                    "Database Error",
                    str(e)
                )

        finally:
            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    # Add button
    tk.Button(
        form,
        text="ADD AMBULANCE",
        command=add_ambulance,
        bg="#2874A6",
        fg="white",
        font=("Arial", 10, "bold")
    ).grid(row=4, column=4, padx=10, pady=10)

    # Find nearest available ambulance
    def find_nearest():

        connection = None
        cursor = None

        try:
            connection = create_connection()

            if connection is None:
                return

            cursor = connection.cursor()

            cursor.execute("""
                SELECT vehicle_number, driver_name,
                       current_location, distance_km
                FROM ambulances
                WHERE status = 'Available'
                ORDER BY distance_km ASC
                LIMIT 1
            """)

            nearest = cursor.fetchone()

            if nearest is None:
                messagebox.showwarning(
                    "No Ambulance",
                    "No available ambulances found."
                )
                return

            messagebox.showinfo(
                "Nearest Ambulance",
                f"Ambulance: {nearest[0]}\n"
                f"Driver: {nearest[1]}\n"
                f"Location: {nearest[2]}\n"
                f"Distance: {nearest[3]} km\n\n"
                "This is a simulated allocation result."
            )

        except Error as e:
            messagebox.showerror(
                "Database Error",
                str(e)
            )

        finally:
            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    # Change availability status
    def toggle_status():

        selected = table.selection()

        if not selected:
            messagebox.showwarning(
                "Select Ambulance",
                "Please select an ambulance from the table."
            )
            return

        values = table.item(selected[0], "values")
        ambulance_id = values[0]
        current_status = values[5]

        new_status = (
            "Unavailable"
            if current_status == "Available"
            else "Available"
        )

        connection = None
        cursor = None

        try:
            connection = create_connection()

            if connection is None:
                return

            cursor = connection.cursor()

            cursor.execute("""
                UPDATE ambulances
                SET status = %s
                WHERE vehicle_number = %s
            """, (new_status, ambulance_id))

            connection.commit()

            refresh_table()

            messagebox.showinfo(
                "Status Updated",
                f"{ambulance_id} is now {new_status}."
            )

        except Error as e:

            if connection and connection.is_connected():
                connection.rollback()

            messagebox.showerror(
                "Database Error",
                str(e)
            )

        finally:
            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    # Action buttons
    actions = tk.Frame(window, bg="#EAF2F8")
    actions.pack(pady=25)

    tk.Button(
        actions,
        text="FIND NEAREST AVAILABLE AMBULANCE",
        command=find_nearest,
        bg="#218838",
        fg="white",
        font=("Arial", 11, "bold"),
        width=35,
        height=2
    ).pack(side="left", padx=10)

    tk.Button(
        actions,
        text="CHANGE AVAILABILITY STATUS",
        command=toggle_status,
        bg="#C0392B",
        fg="white",
        font=("Arial", 11, "bold"),
        width=30,
        height=2
    ).pack(side="left", padx=10)

