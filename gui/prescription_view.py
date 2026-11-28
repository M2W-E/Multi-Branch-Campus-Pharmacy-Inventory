
"""Prescription management screen."""

import tkinter as tk
from tkinter import ttk, messagebox
from uuid import uuid4

from gui.common import (
    Prescription,
    PrescriptionLine,
    add_field,
    run_action,
    make_table
)


class PrescriptionView(ttk.Frame):

    def __init__(self, parent, pharmacy, on_change):
        super().__init__(parent)

        self.pharmacy = pharmacy
        self.on_change = on_change
        self.lines = []
        self.row_ids = {}

        self.patient = add_field(
            self, "Fictional patient ID", 0
        )

        ttk.Label(
            self, text="Select branch"
        ).grid(row=1, column=0, sticky="w", padx=5)

        self.branch_box = ttk.Combobox(
            self, state="readonly", width=25
        )

        self.branch_box.grid(row=1, column=1)

        self.prescriber = add_field(
            self, "Prescriber code", 2
        )

        ttk.Label(
            self, text="Select medicine"
        ).grid(row=3, column=0, sticky="w", padx=5)

        self.code = ttk.Combobox(
            self, state="readonly", width=25
        )

        self.code.grid(row=3, column=1)

        self.qty = add_field(self, "Quantity", 4)

        ttk.Button(
            self,
            text="Add line",
            command=self.add_line
        ).grid(row=3, column=2, padx=5)

        ttk.Button(
            self,
            text="Save prescription",
            command=self.save
        ).grid(row=4, column=2, padx=5)

        self.lines_box = tk.Listbox(
            self, height=4, width=35
        )

        self.lines_box.grid(
            row=5, column=1, pady=5
        )

        ttk.Button(
            self,
            text="Remove selected line",
            command=self.remove_line
        ).grid(row=5, column=2)

        ttk.Button(
            self,
            text="Clear lines",
            command=self.clear_lines
        ).grid(row=6, column=1)

        self.table = make_table(
            self,
            ("id", "patient", "branch", "prescriber", "status"),
            ["ID", "Patient", "Branch", "Prescriber", "Status"],
            height=8,
            width=130
        )

        self.table.grid(
            row=7,
            column=0,
            columnspan=3,
            padx=5,
            pady=10
        )

        self.dispense_button = ttk.Button(
            self,
            text="Dispense selected",
            command=self.dispense
        )

        self.dispense_button.grid(row=8, column=0)

        self.cancel_button = ttk.Button(
            self,
            text="Cancel selected",
            command=self.cancel
        )

        self.cancel_button.grid(row=8, column=1)

        ttk.Label(
            self,
            text="Select a pending prescription to dispense or cancel."
        ).grid(row=9, column=0, columnspan=3, pady=5)

    def add_line(self):

        def action():

            if not self.code.get():
                raise ValueError("Select a medicine.")

            line = PrescriptionLine(
                medicine_code=self.code.get(),
                quantity=int(self.qty.get())
            )

            self.lines.append(line)

            self.lines_box.insert(
                "end",
                f"{line.medicine_code} x {line.quantity}"
            )

            self.qty.delete(0, "end")

        run_action(action)

    def remove_line(self):

        selected = self.lines_box.curselection()

        if not selected:
            return

        index = selected[0]

        del self.lines[index]
        self.lines_box.delete(index)

    def clear_lines(self):

        self.lines.clear()
        self.lines_box.delete(0, "end")

    def save(self):

        def action():

            prescription = Prescription(
                prescription_id=f"RX-{uuid4().hex}",
                patient_id=self.patient.get(),
                branch_id=self.branch_box.get(),
                lines=self.lines,
                prescriber_code=self.prescriber.get() or None
            )

            self.pharmacy.create_prescription(prescription)

        success = run_action(action)
        self.on_change()
        if success:

            self.clear_lines()

            self.patient.delete(0, "end")
            self.prescriber.delete(0, "end")
            self.qty.delete(0, "end")

            messagebox.showinfo(
                "Success",
                "Prescription created successfully."
            )

    def selected_id(self):

        selected = self.table.selection()

        if not selected:

            messagebox.showwarning(
                "Selection required",
                "Select a prescription first."
            )

            return None

        return self.row_ids[selected[0]]

    def _process_selected(self, operation):
        prescription_id = self.selected_id()
        if prescription_id is None:
            return
        try:
            success = run_action(lambda: operation(prescription_id))
        finally:
            self.on_change()
        if success:
            messagebox.showinfo("Success", "Prescription updated successfully.")

    def dispense(self):
        self._process_selected(self.pharmacy.dispense_prescription)

    def cancel(self):
        self._process_selected(self.pharmacy.cancel_prescription)

    def refresh(self):

        branches = self.pharmacy.list_branches()

        self.branch_box["values"] = branches

        if self.branch_box.get() not in branches:
            self.branch_box.set("")

        medicines = [
            medicine.medicine_code
            for medicine in self.pharmacy.list_medicines()
        ]

        self.code["values"] = medicines

        if self.code.get() not in medicines:
            self.code.set("")

        self.table.delete(*self.table.get_children())
        self.row_ids.clear()

        for record in self.pharmacy.list_prescriptions():

            row_id = self.table.insert(
                "", "end", values=record
            )

            self.row_ids[row_id] = record[0]
