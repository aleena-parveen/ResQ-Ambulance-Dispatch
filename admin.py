
import tkinter as tk
from tkinter import ttk, messagebox
from database import create_connection
from mysql.connector import Error
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


def open_admin_dashboard(root):
    window = tk.Toplevel(root)
    window.title("Admin Dashboard")
    window.geometry("1100x750")
    window.configure(bg="#eaf2f8")

    tk.Label(
        window,
        text="ADMIN DASHBOARD",
        font=("Arial", 24, "bold"),
        bg="#eaf2f8",
        fg="#1f4e79"
    ).pack(pady=20)

    stats_frame = tk.Frame(window, bg="#eaf2f8")
    stats_frame.pack(pady=15)

    statistics = [
        ("Total Patients", "patients"),
        ("Total Requests", "requests"),
        ("Pending Requests", "pending"),
        ("Assigned Requests", "assigned"),
        ("Available Ambulances", "available"),
        ("Dispatched Ambulances", "dispatched"),
        ("Total Hospitals", "hospitals")
    ]

    labels = {}

    for index, (title, key) in enumerate(statistics):
        card = tk.Frame(
            stats_frame,
            bg="white",
            width=220,
            height=100,
            highlightbackground="#2874A6",
            highlightthickness=1
        )
        card.grid(
            row=index // 4,
            column=index % 4,
            padx=10,
            pady=10
        )
        card.pack_propagate(False)

        tk.Label(
            card,
            text=title,
            font=("Arial", 11, "bold"),
            bg="white",
            fg="#1f4e79"
        ).pack(pady=10)

        value_label = tk.Label(
            card,
            text="0",
            font=("Arial", 22, "bold"),
            bg="white",
            fg="#2874A6"
        )
        value_label.pack()

        labels[key] = value_label

    chart_frame = tk.Frame(window, bg="white")
    chart_frame.pack(fill="both", expand=True, padx=25, pady=20)

    def refresh_dashboard():
        connection = create_connection()

        if not connection:
            messagebox.showerror(
                "Database Error",
                "Could not connect to the database."
            )
            return

        try:
            cursor = connection.cursor()

            queries = {
                "patients": "SELECT COUNT(*) FROM patients",
                "requests": "SELECT COUNT(*) FROM emergency_requests",
                "pending": """
                    SELECT COUNT(*) FROM emergency_requests
                    WHERE request_status = 'Pending'
                """,
                "assigned": """
                    SELECT COUNT(*) FROM emergency_requests
                    WHERE request_status = 'Assigned'
                """,
                "available": """
                    SELECT COUNT(*) FROM ambulances
                    WHERE status = 'Available'
                """,
                "dispatched": """
                    SELECT COUNT(*) FROM ambulances
                    WHERE status = 'Dispatched'
                """,
                "hospitals": "SELECT COUNT(*) FROM hospitals"
            }

            for key, query in queries.items():
                cursor.execute(query)
                result = cursor.fetchone()[0]
                labels[key].config(text=str(result))

            cursor.execute("""
                SELECT emergency_type, COUNT(*)
                FROM emergency_requests
                GROUP BY emergency_type
            """)

            chart_data = cursor.fetchall()

            for widget in chart_frame.winfo_children():
                widget.destroy()

            figure = Figure(figsize=(8, 3.5), dpi=100)
            axis = figure.add_subplot(111)

            if chart_data:
                names = [row[0] for row in chart_data]
                counts = [row[1] for row in chart_data]

                axis.bar(names, counts)
                axis.set_title("Emergency Types")
                axis.set_xlabel("Emergency Type")
                axis.set_ylabel("Number of Requests")
            else:
                axis.text(
                    0.5, 0.5,
                    "No emergency data available",
                    ha="center",
                    va="center"
                )
                axis.set_axis_off()

            figure.tight_layout()

            canvas = FigureCanvasTkAgg(
                figure,
                master=chart_frame
            )
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)

            cursor.close()

        except Error as e:
            messagebox.showerror("Database Error", str(e))

        finally:
            connection.close()

    tk.Button(
        window,
        text="REFRESH DASHBOARD",
        command=refresh_dashboard,
        font=("Arial", 12, "bold"),
        bg="#2874A6",
        fg="white",
        width=25
    ).pack(pady=10)

    refresh_dashboard()
