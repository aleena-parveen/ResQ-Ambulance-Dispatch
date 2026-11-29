from report import generate_report
from history import open_history
from admin import open_admin_dashboard
from dispatch import open_dispatch
from hospital import open_hospital_management
from ambulance import open_ambulance_management
from patient import open_patient_request
import tkinter as tk
from tkinter import ttk

# Create main application window
root = tk.Tk()
root.title("Automated Ambulance Dispatch System")
root.geometry("1000x750")
root.configure(bg="#EAF2F8")

# Main heading
heading = tk.Label(
    root,
    text="AUTOMATED AMBULANCE DISPATCH SYSTEM",
    font=("Arial", 22, "bold"),
    bg="#183B63",
    fg="white",
    pady=20
)
heading.pack(fill="x")

# Welcome message
welcome = tk.Label(
    root,
    text="Emergency Response Management Dashboard",
    font=("Arial", 16),
    bg="#EAF2F8",
    fg="#183B63"
)
welcome.pack(pady=30)

# Main dashboard frame
# Scrollable dashboard
# Hospital Management function
def hospital_management():
    open_hospital_management(root)


# Admin Dashboard function
def admin_dashboard():
    open_admin_dashboard(root)

container = tk.Frame(root, bg="#EAF2F8")
container.pack(fill="both", expand=True)

canvas = tk.Canvas(container, bg="#EAF2F8", highlightthickness=0)
scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)

dashboard = tk.Frame(canvas, bg="#EAF2F8")

dashboard.bind(
    "<Configure>",
    lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
)

canvas.create_window((0, 0), window=dashboard, anchor="nw", width=960)
canvas.configure(yscrollcommand=scrollbar.set)

canvas.pack(side="left", fill="both", expand=True)
scrollbar.pack(side="right", fill="y")

# Dashboard buttons
buttons = [
    ("Patient Emergency Request", lambda: open_patient_request(root)),
    ("Ambulance Management", lambda: open_ambulance_management(root)),
    ("Hospital Management", hospital_management),
    ("Emergency History", lambda: open_history(root)),
    ("Automatic Ambulance Dispatch", lambda: open_dispatch(root)),
    ("Generate PDF Report", generate_report),
    ("Admin Dashboard", admin_dashboard)
]

for button_text, action in buttons:
    tk.Button(
        dashboard,
        text=button_text,
        font=("Arial", 14, "bold"),
        width=30,
        height=2,
        bg="#2874A6",
        fg="white",
        activebackground="#1B4F72",
        command=action
    ).pack(pady=12)
    
# Footer
footer = tk.Label(
    root,
    text="Emergency Dispatch System | Project Prototype",
    font=("Arial", 10),
    bg="#EAF2F8",
    fg="gray"
)
footer.pack(side="bottom", pady=15)

# Run application
root.mainloop()
