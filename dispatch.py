
import tkinter as tk
from tkinter import ttk, messagebox
from database import create_connection
from mysql.connector import Error

RATE_PER_KM = 15


def open_dispatch(root):
    window = tk.Toplevel(root)
    window.title("Automatic Ambulance Dispatch")
    window.geometry("1100x750")
    window.configure(bg="#eaf2f8")

    tk.Label(
        window,
        text="AUTOMATIC AMBULANCE DISPATCH",
        font=("Arial", 20, "bold"),
        bg="#eaf2f8",
        fg="#1f4e79"
    ).pack(pady=15)

    columns = (
        "Request ID", "Patient ID", "Location",
        "Emergency", "Severity", "Status",
        "Trip Distance", "Estimated Cost"
    )

    table = ttk.Treeview(
        window, columns=columns, show="headings", height=12
    )

    for col in columns:
        table.heading(col, text=col)
        table.column(col, width=125)

    table.pack(fill="both", expand=True, padx=15, pady=10)

    # Cost predictor input
    cost_frame = tk.Frame(window, bg="#eaf2f8")
    cost_frame.pack(pady=10)

    tk.Label(
        cost_frame,
        text="Trip Distance (km):",
        font=("Arial", 12, "bold"),
        bg="#eaf2f8"
    ).grid(row=0, column=0, padx=10)

    distance_entry = tk.Entry(cost_frame, font=("Arial", 12), width=12)
    distance_entry.grid(row=0, column=1, padx=10)

    tk.Label(
        cost_frame,
        text="Rate: ₹15 per km",
        font=("Arial", 12, "bold"),
        bg="#eaf2f8",
        fg="#1f4e79"
    ).grid(row=0, column=2, padx=15)

    cost_label = tk.Label(
        window,
        text="Estimated Cost: ₹0.00",
        font=("Arial", 16, "bold"),
        bg="#eaf2f8",
        fg="#1f4e79"
    )
    cost_label.pack(pady=5)

    def calculate_cost():
        try:
            distance = float(distance_entry.get())

            if distance <= 0:
                raise ValueError

            cost = distance * RATE_PER_KM
            cost_label.config(text=f"Estimated Cost: ₹{cost:.2f}")
            return distance, cost

        except ValueError:
            messagebox.showwarning(
                "Invalid Distance",
                "Enter a valid distance greater than 0."
            )
            return None

    def refresh_requests():
        for item in table.get_children():
            table.delete(item)

        connection = create_connection()

        if connection:
            cursor = connection.cursor()

            try:
                cursor.execute("""
                    SELECT request_id, patient_id, pickup_location,
                           emergency_type, severity, request_status,
                           trip_distance_km, estimated_cost
                    FROM emergency_requests
                    ORDER BY request_time DESC
                """)

                for row in cursor.fetchall():
                    table.insert("", "end", values=row)

            except Error as e:
                messagebox.showerror("Database Error", str(e))

            finally:
                cursor.close()
                connection.close()

    def dispatch_ambulance():
        selected = table.selection()

        if not selected:
            messagebox.showwarning(
                "Select Request",
                "Please select an emergency request."
            )
            return

        request = table.item(selected[0])["values"]
        request_id = request[0]

        # Calculate estimated trip cost
        result = calculate_cost()

        if result is None:
            return

        distance, cost = result

        connection = create_connection()

        if not connection:
            messagebox.showerror("Error", "Database connection failed.")
            return

        cursor = connection.cursor()

        try:
            connection.start_transaction()

            cursor.execute("""
                SELECT ambulance_id, vehicle_number
                FROM ambulances
                WHERE status = 'Available'
                ORDER BY distance_km ASC
                LIMIT 1
                FOR UPDATE
            """)

            ambulance = cursor.fetchone()

            if not ambulance:
                connection.rollback()
                messagebox.showwarning(
                    "No Ambulance",
                    "No available ambulance found."
                )
                return

            ambulance_id, vehicle_number = ambulance

            cursor.execute("""
                UPDATE emergency_requests
                SET ambulance_id = %s,
                    request_status = 'Assigned',
                    trip_distance_km = %s,
                    estimated_cost = %s
                WHERE request_id = %s
                  AND request_status = 'Pending'
            """, (ambulance_id, distance, cost, request_id))

            if cursor.rowcount == 0:
                connection.rollback()
                messagebox.showwarning(
                    "Already Assigned",
                    "This request is no longer pending."
                )
                return

            cursor.execute("""
                UPDATE ambulances
                SET status = 'Dispatched'
                WHERE ambulance_id = %s
            """, (ambulance_id,))

            connection.commit()

            messagebox.showinfo(
                "Dispatch Successful",
                f"Ambulance {vehicle_number} assigned!\n"
                f"Request ID: {request_id}\n"
                f"Trip Distance: {distance} km\n"
                f"Estimated Cost: ₹{cost:.2f}"
            )

            refresh_requests()

        except Error as e:
            connection.rollback()
            messagebox.showerror("Database Error", str(e))

        finally:
            cursor.close()
            connection.close()

    tk.Button(
        window,
        text="CALCULATE COST",
        command=calculate_cost,
        bg="#2874A6",
        fg="white",
        font=("Arial", 11, "bold"),
        width=20
    ).pack(pady=5)

    tk.Button(
        window,
        text="DISPATCH AMBULANCE",
        command=dispatch_ambulance,
        bg="#1f77b4",
        fg="white",
        font=("Arial", 12, "bold"),
        width=25
    ).pack(pady=5)

    tk.Button(
        window,
        text="REFRESH REQUESTS",
        command=refresh_requests,
        width=25
    ).pack(pady=5)

    refresh_requests()
