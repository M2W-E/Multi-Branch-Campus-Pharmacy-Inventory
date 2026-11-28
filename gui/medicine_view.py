
"""Medicine registration screen."""

import tkinter as tk
from tkinter import ttk, messagebox

from gui.common import (
    OrdinaryMedicine,
    ControlledMedicine,
    add_field,
    run_action,
    make_table,
    fill_table
)


class MedicineView(ttk.Frame):

    def __init__(self, parent, pharmacy, on_change):
        super().__init__(parent)

        self.pharmacy = pharmacy
        self.on_change = on_change

        self.code = add_field(self, "Medicine code", 0)
        self.name = add_field(self, "Medicine name", 1)
        self.price = add_field(self, "Unit price (UGX)", 2)
        self.reorder = add_field(self, "Reorder level", 3)

        self.controlled = tk.BooleanVar()

        ttk.Checkbutton(
            self,
            text="Controlled medicine",
            variable=self.controlled
        ).grid(row=4, column=1, sticky="w")

        ttk.Button(
            self,
            text="Save medicine",
            command=self.save
        ).grid(row=5, column=1, pady=8)

        self.table = make_table(
            self,
            ("code", "name", "price", "reorder", "type"),
            ["Code", "Name", "Price (UGX)", "Reorder", "Type"],
            height=10
        )

        self.table.grid(
            row=6,
            column=0,
            columnspan=3,
            padx=5,
            pady=5
        )

    def save(self):

        def action():

            kind = (
                ControlledMedicine
                if self.controlled.get()
                else OrdinaryMedicine
            )

            medicine = kind(
                medicine_code=self.code.get(),
                name=self.name.get(),
                unit_price=self.price.get(),
                reorder_level=int(self.reorder.get())
            )

            self.pharmacy.add_medicine(medicine)

        if run_action(action):

            self.code.delete(0, "end")
            self.name.delete(0, "end")
            self.price.delete(0, "end")
            self.reorder.delete(0, "end")
            self.controlled.set(False)

            self.on_change()

            messagebox.showinfo(
                "Success",
                "Medicine registered successfully."
            )

    def refresh(self):

        rows = [
            (
                medicine.medicine_code,
                medicine.name,
                str(medicine.unit_price),
                medicine.reorder_level,
                medicine.medicine_type.title()
            )
            for medicine in self.pharmacy.list_medicines()
        ]

        fill_table(self.table, rows)
