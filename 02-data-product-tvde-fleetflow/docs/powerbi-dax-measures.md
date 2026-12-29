# Power BI Semantic Model & DAX Measures: TVDE FleetFlow

**Model Grain:** Star Schema (`fact_trips`, `fact_expenses`, `fact_daily_driver_reconciliation` joined to `dim_driver`, `dim_vehicle`, `dim_date`, `dim_expense_category`)  
**Currency:** EUR (`€#,##0.00`) | **Fiscal Note:** Transport revenue includes 6% IVA; fuel and tolls include 23% IVA.

---

## Core DAX Measures

### 1. Net Fleet Revenue
Total net platform payouts across Uber and Bolt after platform commissions, excluding passenger-paid cash already retained by the driver where applicable.
```dax
Net Fleet Revenue =
SUM ( fact_trips[net_payout_eur] )
```

### 2. Total Fuel Cost (Prio)
Total gross fuel and EV charging spend recorded on Prio Energy fleet cards.
```dax
Total Fuel Cost (Prio) =
CALCULATE (
    SUM ( fact_expenses[gross_amount_eur] ),
    dim_expense_category[category_code] = "FUEL_PRIO"
)
```

### 3. Total Tolls (Via Verde)
Total Via Verde toll charges, with an accompanying breakdown separating fleet-absorbed deadhead tolls from passenger-reimbursed trip tolls.
```dax
Total Tolls (Via Verde) =
CALCULATE (
    SUM ( fact_expenses[gross_amount_eur] ),
    dim_expense_category[category_code] = "TOLL_VIAVERDE"
)
```

### 4. Average Hourly Earnings
Net platform revenue generated per active on-trip hour across the selected period.
```dax
Average Hourly Earnings =
VAR TotalHours = DIVIDE ( SUM ( fact_trips[duration_minutes] ), 60, 0 )
RETURN
    DIVIDE ( [Net Fleet Revenue], TotalHours, 0 )
```

### 5. Driver Utilization Rate
Ratio of active paid trip time to total scheduled shift hours (assuming an 8-hour standard TVDE shift per active driving day).
```dax
Driver Utilization Rate =
VAR ActiveTripHours = DIVIDE ( SUM ( fact_trips[duration_minutes] ), 60, 0 )
VAR ActiveDriverDays =
    SUMX (
        VALUES ( fact_trips[driver_sk] ),
        DISTINCTCOUNT ( fact_trips[date_sk] )
    )
VAR ScheduledShiftHours = ActiveDriverDays * 8
RETURN
    DIVIDE ( ActiveTripHours, ScheduledShiftHours, 0 )
```

### 6. Net Profit Margin %
Operator net margin after driver net payout, fuel, deadhead tolls, and other fleet expenses, divided by Net Fleet Revenue.
```dax
Net Profit Margin % =
VAR OperatorMargin = SUM ( fact_daily_driver_reconciliation[operator_margin_eur] )
RETURN
    DIVIDE ( OperatorMargin, [Net Fleet Revenue], 0 )
```

### 7. Reconciliation Discrepancy Count
Count of daily driver settlement records flagged with an absolute variance exceeding `EUR 0.05`.
```dax
Reconciliation Discrepancy Count =
CALCULATE (
    COUNTROWS ( fact_daily_driver_reconciliation ),
    fact_daily_driver_reconciliation[has_discrepancy] = TRUE ()
)
```
