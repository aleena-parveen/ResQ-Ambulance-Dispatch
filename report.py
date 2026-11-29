
import os
from datetime import datetime
from tkinter import filedialog, messagebox
from database import create_connection
from mysql.connector import Error

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet


def generate_report():
    connection = create_connection()

    if not connection:
        messagebox.showerror("Error", "Database connection failed.")
        return

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                er.request_id,
                p.patient_name,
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

        records = cursor.fetchall()

        cursor.close()

        if not records:
            messagebox.showinfo(
                "No Records",
                "There are no emergency records to export."
            )
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")],
            initialfile="Ambulance_Dispatch_Report.pdf"
        )

        if not file_path:
            return

        document = SimpleDocTemplate(
            file_path,
            pagesize=landscape(A4)
        )

        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph(
            "AUTOMATED AMBULANCE DISPATCH SYSTEM",
            styles["Title"]
        ))

        elements.append(Spacer(1, 10))

        elements.append(Paragraph(
            "Emergency Request Report",
            styles["Heading2"]
        ))

        elements.append(Paragraph(
            "Generated on: " + datetime.now().strftime("%d-%m-%Y %H:%M"),
            styles["Normal"]
        ))

        elements.append(Spacer(1, 20))

        data = [[
            "Request ID",
            "Patient",
            "Emergency",
            "Severity",
            "Location",
            "Ambulance ID",
            "Status",
            "Request Time"
        ]]

        for record in records:
            data.append([
                str(value) if value is not None else "-"
                for value in record
            ])

        table = Table(data, repeatRows=1)

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2874A6")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#EAF2F8")]),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7)
        ]))

        elements.append(table)
        document.build(elements)

        messagebox.showinfo(
            "Report Generated",
            f"PDF report saved successfully!\n\n{file_path}"
        )

    except Error as e:
        messagebox.showerror("Database Error", str(e))

    except Exception as e:
        messagebox.showerror("Report Error", str(e))

    finally:
        connection.close()
