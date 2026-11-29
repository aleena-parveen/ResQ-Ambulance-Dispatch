
import tkinter as tk
from tkinter import ttk, messagebox
from database import create_connection
from mysql.connector import Error


def open_history(root):
    window = tk.Toplevel(root)
    window.title("Emergency History")
    window.geometry("1100x650")
    window.configure(bg="#eaf2f8")

    tk.Label(
        window,
        text="EMERGENCY HISTORY",
        font=("Arial", 22, "bold"),
        bg="#eaf2f8",
        fg="#1f4e79"
    ).pack(pady=20)

    columns = (
        "Request ID",
        "Patient Name",
        "Age",
        "Emergency Type",
        "Severity",
        "Pickup Location",
        "Ambulance ID",
        "Status",
        "Request Time"
    )

    table = ttk.Treeview(
        window,
        columns=columns,
        show="headings",
        height=18
    )

    for col in columns:
        table.heading(col, text=col)
        table.column(col, width=115, anchor="center")

    table.pack(fill="both", expand=True, padx=15, pady=15)

    def refresh_history():
        for item in table.get_children():
            table.delete(item)

        connection = create_connection()

        if not connection:
            messagebox.showerror(
                "Database Error",
                "Could not connect to database."
            )
            return

        try:
            cursor = connection.cursor()

            cursor.execute("""
                SELECT
                    er.request_id,
                    p.patient_name,
                    p.age,
                    er.emergency_type,
                    er.severity,
                    er.pickup_location,
                    er.ambulance_id,
                    er.request_status,
                    er.request_time
                FROM emergency_requests er
                JOIN patients p
                    ON er.patient_id = p.patient_id
                ORDER BY er.request_time DESC
            """)

            for row in cursor.fetchall():
                table.insert("", "end", values=row)

            cursor.close()

        except Error as e:
            messagebox.showerror("Database Error", str(e))

        finally:
            connection.close()

    tk.Button(
        window,
        text="REFRESH HISTORY",
        command=refresh_history,
        font=("Arial", 12, "bold"),
        bg="#2874A6",
        fg="white",
        width=22
    ).pack(pady=10)

    refresh_history()

