
"""Live low-stock reporting screen."""

from tkinter import ttk

from gui.common import (
    make_table,
    fill_table,
    run_action
)


class ReportsView(ttk.Frame):

    def __init__(self, parent, pharmacy, on_change):
        super().__init__(parent)

        self.pharmacy = pharmacy

        ttk.Label(
            self,
            text="Low Stock Report",
            font=("Arial", 16, "bold")
        ).pack(pady=10)

        filters = ttk.Frame(self)
        filters.pack(pady=5)

        ttk.Label(
            filters,
            text="Select branch:"
        ).pack(side="left", padx=5)

        self.branch_box = ttk.Combobox(
            filters,
            state="readonly",
            width=25
        )

        self.branch_box.pack(side="left", padx=5)

        self.branch_box.bind(
            "<<ComboboxSelected>>",
            lambda event: run_action(self.refresh)
        )

        ttk.Button(
            filters,
            text="Refresh report",
            command=lambda: run_action(self.refresh)
        ).pack(side="left", padx=5)

        self.table = make_table(
            self,
            ("branch", "code", "name", "qty", "reorder"),
            [
                "Branch",
                "Medicine code",
                "Medicine name",
                "Quantity",
                "Reorder level"
            ],
            height=15,
            width=140
        )

        self.table.pack(
            padx=10,
            pady=10,
            fill="both",
            expand=True
        )

        self.summary = ttk.Label(self, text="")
        self.summary.pack(pady=5)

    def refresh(self):

        previous_index = self.branch_box.current()
        previous = self.branch_box.get()

        branches = self.pharmacy.list_branches()

        self.branch_box["values"] = [
            "All branches"
        ] + branches

        if previous_index > 0 and previous in branches:
            self.branch_box.current(
                branches.index(previous) + 1
            )
        else:
            self.branch_box.current(0)

        selected = (
            None
            if self.branch_box.current() == 0
            else self.branch_box.get()
        )

        records = self.pharmacy.low_stock(selected)

        fill_table(self.table, records)

        self.summary.config(
            text=f"Low-stock records found: {len(records)}"
        )
