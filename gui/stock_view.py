
"""Branch and stock management screen."""

from tkinter import ttk, messagebox

from gui.common import (
    add_field,
    run_action,
    make_table,
    fill_table
)


class StockView(ttk.Frame):

    def __init__(self, parent, pharmacy, on_change):
        super().__init__(parent)

        self.pharmacy = pharmacy
        self.on_change = on_change

        # Branch registration

        self.branch_id = add_field(
            self, "Branch ID", 0
        )

        self.branch_name = add_field(
            self, "Branch name", 1
        )

        ttk.Button(
            self,
            text="Add branch",
            command=self.add_branch
        ).grid(row=1, column=2, padx=5)

        ttk.Separator(
            self, orient="horizontal"
        ).grid(
            row=2,
            column=0,
            columnspan=3,
            sticky="ew",
            pady=10
        )

        # Stock receipt

        ttk.Label(
            self, text="Select branch"
        ).grid(row=3, column=0, sticky="w", padx=5)

        self.branch_box = ttk.Combobox(
            self,
            state="readonly",
            width=22
        )

        self.branch_box.grid(
            row=3, column=1, pady=4
        )

        ttk.Label(
            self, text="Select medicine"
        ).grid(row=4, column=0, sticky="w", padx=5)

        self.code = ttk.Combobox(
            self,
            state="readonly",
            width=22
        )

        self.code.grid(
            row=4, column=1, pady=4
        )

        self.qty = add_field(
            self, "Quantity received", 5
        )

        ttk.Button(
            self,
            text="Receive stock",
            command=self.receive
        ).grid(row=6, column=1, pady=8)

        self.result = ttk.Label(self, text="")

        self.result.grid(
            row=7,
            column=0,
            columnspan=3
        )

        # Inventory table

        self.table = make_table(
            self,
            ("branch", "medicine", "quantity"),
            ["Branch ID", "Medicine code", "Quantity"],
            height=8,
            width=175
        )

        self.table.grid(
            row=8,
            column=0,
            columnspan=3,
            padx=5,
            pady=8
        )

    def add_branch(self):

        def action():
            self.pharmacy.add_branch(
                self.branch_id.get(),
                self.branch_name.get()
            )

        if run_action(action):

            self.branch_id.delete(0, "end")
            self.branch_name.delete(0, "end")

            self.on_change()

            messagebox.showinfo(
                "Success",
                "Branch registered successfully."
            )

    def receive(self):

        def action():

            branch = self.branch_box.get()
            code = self.code.get()

            if not branch:
                raise ValueError("Select a branch.")

            if not code:
                raise ValueError("Select a medicine.")

            quantity = int(self.qty.get())

            balance = self.pharmacy.receive_stock(
                branch,
                code,
                quantity
            )

            self.result.config(
                text=f"Stock of {code} at {branch}: {balance}"
            )

        if run_action(action):

            self.qty.delete(0, "end")

            self.on_change()

            messagebox.showinfo(
                "Success",
                "Stock received successfully."
            )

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

        rows = [
            (
                record["branch_id"],
                record["medicine_code"],
                record["quantity"]
            )
            for record in self.pharmacy.list_stock()
        ]

        fill_table(self.table, rows)
