from dataclasses import dataclass
from decimal import Decimal, localcontext
import csv

@dataclass(frozen=True)
class StockRecord:
    branch: str
    medicine: str
    quantity: int
    reorder_level: int
    unit_price: Decimal
    def __post_init__(self):
        if any(type(n) is not int or n < 0 for n in (self.quantity,self.reorder_level)):
            raise ValueError('Invalid stock quantity')
        price = Decimal(str(self.unit_price))
        if not price.is_finite() or price < 0:
            raise ValueError('Invalid price')
        object.__setattr__(self,'unit_price',price)

class ReportService:
    def __init__(self, records):
        self.records = tuple(records)
    def inventory(self, branch=None):
        return sorted((r for r in self.records if branch is None or r.branch == branch),key=lambda r:(r.branch,r.medicine))
    def low_stock(self, branch=None):
        return [r for r in self.inventory(branch) if r.quantity <= r.reorder_level]
    def out_of_stock(self, branch=None):
        return [r for r in self.inventory(branch) if r.quantity == 0]
    def valuation(self, branch=None):
        records = self.inventory(branch)
        if not records:
            return Decimal('0')

        # Allow every product to fit, including fractional places and carries.
        lowest_place = min(0, min(record.unit_price.as_tuple().exponent for record in records))
        highest_place = max(
            record.unit_price.adjusted() + Decimal(record.quantity).adjusted() + 1
            for record in records
        )
        carry_digits = len(str(len(records)))
        required_precision = highest_place - lowest_place + 1 + carry_digits

        with localcontext() as context:
            context.prec = max(context.prec, required_precision)
            return sum((record.quantity * record.unit_price for record in records), Decimal('0'))
    def branch_summary(self):
        return {b: {'units':sum(r.quantity for r in self.inventory(b)), 'low_stock':len(self.low_stock(b)), 'out_of_stock':len(self.out_of_stock(b)), 'value':self.valuation(b)} for b in sorted({r.branch for r in self.records})}
    def export_csv(self,path,branch=None):
        def safe(s):
            return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
        with open(path,'w',newline='',encoding='utf-8') as f:
            writer=csv.writer(f)
            writer.writerow(['branch','medicine','quantity','reorder_level','unit_price'])
            for r in self.inventory(branch):
                writer.writerow([safe(r.branch),safe(r.medicine),r.quantity,r.reorder_level,r.unit_price])
