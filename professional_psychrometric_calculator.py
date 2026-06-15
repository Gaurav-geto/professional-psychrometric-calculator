
# Professional Psychrometric Calculator
# Requirements:
# pip install psychrolib reportlab

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
import math

from psychrolib import *
from reportlab.pdfgen import canvas

SetUnitSystem(SI)

def pressure_from_altitude(h):
    return 101325 * (1 - 2.25577e-5 * h) ** 5.25588

class App:
    def __init__(self, root):
        self.root = root
        root.title("Professional Psychrometric Calculator")
        root.geometry("950x700")

        self.results = []

        top = ttk.LabelFrame(root, text="Inputs")
        top.pack(fill="x", padx=10, pady=10)

        ttk.Label(top, text="Dry Bulb Temp (°C)").grid(row=0, column=0, padx=5, pady=5)
        self.dbt = ttk.Entry(top, width=20)
        self.dbt.grid(row=0, column=1)

        ttk.Label(top, text="Mode").grid(row=1, column=0, padx=5, pady=5)
        self.mode = ttk.Combobox(top, values=["Relative Humidity", "Wet Bulb Temperature"], state="readonly")
        self.mode.current(0)
        self.mode.grid(row=1, column=1)
        self.mode.bind("<<ComboboxSelected>>", self.update_label)

        self.secondary_label = ttk.Label(top, text="Relative Humidity (%)")
        self.secondary_label.grid(row=2, column=0, padx=5, pady=5)

        self.secondary = ttk.Entry(top, width=20)
        self.secondary.grid(row=2, column=1)

        ttk.Label(top, text="Altitude (m)").grid(row=0, column=2, padx=5, pady=5)
        self.altitude = ttk.Entry(top, width=20)
        self.altitude.insert(0, "0")
        self.altitude.grid(row=0, column=3)

        ttk.Label(top, text="Pressure (Pa)").grid(row=1, column=2, padx=5, pady=5)
        self.pressure = ttk.Entry(top, width=20)
        self.pressure.grid(row=1, column=3)

        ttk.Label(top, text="Leave pressure blank for auto calculation").grid(row=2, column=2, columnspan=2, sticky="w")

        btns = ttk.Frame(root)
        btns.pack(fill="x", padx=10)

        ttk.Button(btns, text="Calculate", command=self.calculate).pack(side="left", padx=5)
        ttk.Button(btns, text="Clear", command=self.clear).pack(side="left", padx=5)
        ttk.Button(btns, text="Save PDF", command=self.save_pdf).pack(side="left", padx=5)

        frame = ttk.LabelFrame(root, text="Results")
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        cols = ("Parameter", "Value", "Unit")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings")
        for c in cols:
            self.tree.heading(c, text=c)

        self.tree.column("Parameter", width=320)
        self.tree.column("Value", width=180, anchor="center")
        self.tree.column("Unit", width=150, anchor="center")

        self.tree.pack(fill="both", expand=True)

        self.status = tk.StringVar(value="Ready")
        ttk.Label(root, textvariable=self.status).pack(fill="x", padx=10, pady=5)

    def update_label(self, event=None):
        if self.mode.get() == "Relative Humidity":
            self.secondary_label.config(text="Relative Humidity (%)")
        else:
            self.secondary_label.config(text="Wet Bulb Temperature (°C)")

    def calculate(self):
        try:
            for i in self.tree.get_children():
                self.tree.delete(i)

            dbt = float(self.dbt.get())
            altitude = float(self.altitude.get())

            pressure = float(self.pressure.get()) if self.pressure.get().strip() else pressure_from_altitude(altitude)

            if self.mode.get() == "Relative Humidity":
                rh = float(self.secondary.get()) / 100.0
                w = GetHumRatioFromRelHum(dbt, rh, pressure)
                wbt = GetTWetBulbFromRelHum(dbt, rh, pressure)
                dew = GetTDewPointFromRelHum(dbt, rh)
            else:
                wbt = float(self.secondary.get())
                w = GetHumRatioFromTWetBulb(dbt, wbt, pressure)
                rh = GetRelHumFromTWetBulb(dbt, wbt, pressure)
                dew = GetTDewPointFromHumRatio(dbt, w, pressure)

            h = GetMoistAirEnthalpy(dbt, w)
            sv = GetMoistAirVolume(dbt, w, pressure)
            density = 1 / sv
            vap_pressure = GetVapPresFromRelHum(dbt, rh)
            sat_ratio = GetSatHumRatio(dbt, pressure)
            degree_sat = w / sat_ratio

            self.results = [
                ("Dry Bulb Temperature", f"{dbt:.2f}", "°C"),
                ("Pressure", f"{pressure:.2f}", "Pa"),
                ("Altitude", f"{altitude:.2f}", "m"),
                ("Relative Humidity", f"{rh*100:.2f}", "%"),
                ("Wet Bulb Temperature", f"{wbt:.2f}", "°C"),
                ("Dew Point Temperature", f"{dew:.2f}", "°C"),
                ("Humidity Ratio", f"{w:.6f}", "kg/kg"),
                ("Enthalpy", f"{h/1000:.2f}", "kJ/kg"),
                ("Specific Volume", f"{sv:.4f}", "m³/kg"),
                ("Density", f"{density:.4f}", "kg/m³"),
                ("Vapor Pressure", f"{vap_pressure:.2f}", "Pa"),
                ("Degree of Saturation", f"{degree_sat:.4f}", "-"),
            ]

            for row in self.results:
                self.tree.insert("", "end", values=row)

            self.status.set("Calculation completed successfully")

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def clear(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        self.results = []
        self.status.set("Cleared")

    def save_pdf(self):
        if not self.results:
            messagebox.showwarning("Warning", "Calculate first")
            return

        file = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if not file:
            return

        pdf = canvas.Canvas(file)
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(50, 800, "Psychrometric Calculator Report")

        pdf.setFont("Helvetica", 10)
        pdf.drawString(50, 780, f"Generated: {datetime.now()}")

        y = 740
        for p, v, u in self.results:
            pdf.drawString(50, y, p)
            pdf.drawString(320, y, v)
            pdf.drawString(420, y, u)
            y -= 20

        pdf.save()
        messagebox.showinfo("Success", "PDF saved successfully")

root = tk.Tk()
App(root)
root.mainloop()
