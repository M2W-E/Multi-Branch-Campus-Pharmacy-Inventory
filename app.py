
"""Main application entry point."""

import tkinter as tk
from tkinter import ttk

from pharmacy import Pharmacy
from database import DATABASE_PATH

from gui.medicine_view import MedicineView
from gui.stock_view import StockView
from gui.prescription_view import PrescriptionView
from gui.reports_view import ReportsView
from gui.common import run_action


class App(tk.Tk):

    def __init__(self, pharmacy):
        super().__init__()

        self.pharmacy = pharmacy

        self.title("UCU Campus Pharmacy Management System")
        self.geometry("1100x800")
        self.minsize(850, 650)

        style = ttk.Style(self)

        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure(
            "TButton",
            padding=6
        )

        style.configure(
            "TNotebook.Tab",
            padding=(15, 8)
        )

        heading = ttk.Label(
            self,
            text="Multi-Branch Campus Pharmacy",
            font=("Arial", 20, "bold")
        )

        heading.pack(pady=(15, 5))

        ttk.Label(
            self,
            text="Inventory, Prescriptions and Reporting"
        ).pack(pady=(0, 10))

        tabs = ttk.Notebook(self)

        tabs.pack(
            fill="both",
            expand=True,
            padx=12,
            pady=10
        )

        self.views = [
            (
                MedicineView(
                    tabs, pharmacy, self.refresh_all
                ),
                "Medicines"
            ),
            (
                StockView(
                    tabs, pharmacy, self.refresh_all
                ),
                "Branches & Stock"
            ),
            (
                PrescriptionView(
                    tabs, pharmacy, self.refresh_all
                ),
                "Prescriptions"
            ),
            (
                ReportsView(
                    tabs, pharmacy, self.refresh_all
                ),
                "Low Stock Reports"
            )
        ]

        for view, title in self.views:
            tabs.add(view, text=title)

        self.refresh_all()

    def refresh_all(self):

        for view, _ in self.views:
            run_action(view.refresh)


if __name__ == "__main__":

    pharmacy = Pharmacy(DATABASE_PATH)

    app = App(pharmacy)

    app.mainloop()
