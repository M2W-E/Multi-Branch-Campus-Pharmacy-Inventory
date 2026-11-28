from reports import StockRecord, ReportService
records=[StockRecord('Jinja','Paracetamol',5,10,500),StockRecord('Jinja','ORS',0,5,1000),StockRecord('Main','Paracetamol',30,10,500)]
if __name__=='__main__':
    service=ReportService(records)
    print('DEMO DATA ONLY')
    print('Low stock:',service.low_stock())
    print('Out of stock:',service.out_of_stock())
    print('Summary:',service.branch_summary())
    print('Total value (UGX):',service.valuation())
    service.export_csv('demo_report.csv')
