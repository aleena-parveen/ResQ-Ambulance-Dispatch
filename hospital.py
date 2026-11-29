
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from database import create_connection
from mysql.connector import Error


def open_hospital_management(root):

    window = tk.Toplevel(root)
    window.title("Hospital Management")
    window.geometry("1000x650")
    window.configure(bg="#EAF2F8")

    # Heading
    tk.Label(
        window,
        text="HOSPITAL MANAGEMENT",
        font=("Arial", 20, "bold"),
        bg="#183B63",
        fg="white",
        pady=18
    ).pack(fill="x")

    # Hospital table
    table_frame = tk.Frame(window, bg="#EAF2F8")
    table_frame.pack(pady=20, padx=15, fill="x")

    columns = (
        "ID",
        "Hospital Name",
        "Address",
        "Contact",
        "Available Beds"
    )

    table = ttk.Treeview(
        table_frame,
        columns=columns,
        show="headings",
        height=9
    )

    for col in columns:
        table.heading(col, text=col)
        table.column(col, width=180, anchor="center")

    table.pack(fill="x")

    # Load hospitals from database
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
                SELECT hospital_id, hospital_name,
                       address, contact, available_beds
                FROM hospitals
                ORDER BY hospital_id
            """)

            records = cursor.fetchall()

            for hospital in records:
                table.insert(
                    "",
                    "end",
                    values=hospital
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

    # Registration form
    form = tk.LabelFrame(
        window,
        text="Register New Hospital",
        font=("Arial", 12, "bold"),
        bg="#EAF2F8",
        padx=15,
        pady=15
    )
    form.pack(padx=20, fill="x")

    entries = {}

    fields = [
        ("Hospital Name", "name"),
        ("Address", "address"),
        ("Contact Number", "contact"),
        ("Available Beds", "beds")
    ]

    for i, (label, key) in enumerate(fields):

        row = i // 2
        col = (i % 2) * 2

        tk.Label(
            form,
            text=label,
            bg="#EAF2F8",
            font=("Arial", 11)
        ).grid(
            row=row * 2,
            column=col,
            padx=10,
            pady=6,
            sticky="w"
        )

        entry = tk.Entry(form, width=30, font=("Arial", 11))
        entry.grid(
            row=row * 2 + 1,
            column=col,
            padx=10,
            pady=6
        )

        entries[key] = entry

    # Register hospital
    def add_hospital():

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
            beds = int(data["beds"])

            if beds < 0:
                raise ValueError

        except ValueError:
            messagebox.showwarning(
                "Invalid Beds",
                "Enter a valid non-negative number of beds."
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
                INSERT INTO hospitals
                (hospital_name, address, contact, available_beds)
                VALUES (%s, %s, %s, %s)
            """

            values = (
                data["name"],
                data["address"],
                data["contact"],
                beds
            )

            cursor.execute(query, values)
            connection.commit()

            messagebox.showinfo(
                "Success",
                "Hospital registered successfully!"
            )

            for entry in entries.values():
                entry.delete(0, tk.END)

            refresh_table()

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

    tk.Button(
        form,
        text="ADD HOSPITAL",
        command=add_hospital,
        bg="#2874A6",
        fg="white",
        font=("Arial", 11, "bold"),
        width=20
    ).grid(row=4, column=1, pady=15)

    # Update available beds
    def update_beds():

        selected = table.selection()

        if not selected:
            messagebox.showwarning(
                "Select Hospital",
                "Please select a hospital from the table."
            )
            return

        hospital_id = table.item(
            selected[0], "values"
        )[0]

        new_beds =simpledialog.askstring(
            "Update Available Beds",
            "Enter the updated number of available beds:"
        )

        if new_beds is None:
            return

        try:
            new_beds = int(new_beds)

            if new_beds < 0:
                raise ValueError

        except ValueError:
            messagebox.showwarning(
                "Invalid Number",
                "Enter a valid non-negative number."
            )
            return

        connection = None
        cursor = None

        try:
            connection = create_connection()

            if connection is None:
                return

            cursor = connection.cursor()

            cursor.execute("""
                UPDATE hospitals
                SET available_beds = %s
                WHERE hospital_id = %s
            """, (new_beds, hospital_id))

            connection.commit()

            refresh_table()

            messagebox.showinfo(
                "Success",
                "Available beds updated successfully!"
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
        text="REFRESH HOSPITAL LIST",
        command=refresh_table,
        bg="#2874A6",
        fg="white",
        font=("Arial", 11, "bold"),
        width=25,
        height=2
    ).pack(side="left", padx=10)

    tk.Button(
        actions,
        text="UPDATE AVAILABLE BEDS",
        command=update_beds,
        bg="#218838",
        fg="white",
        font=("Arial", 11, "bold"),
        width=25,
        height=2
    ).pack(side="left", padx=10)
