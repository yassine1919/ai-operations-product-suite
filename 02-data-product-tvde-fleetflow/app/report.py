"""Console KPI report and self-contained HTML dashboard builder (stdlib only)."""

import html
import sqlite3
from pathlib import Path


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    db_path = base_dir / "fleetflow.db"
    html_path = base_dir / "index.html"

    if not db_path.exists():
        raise FileNotFoundError(f"Missing {db_path}. Run pipeline.py first.")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    kpis = conn.execute(
        """
        SELECT
            COUNT(*) AS total_trips,
            ROUND(SUM(gross_fare_eur), 2) AS gross_fare_eur,
            ROUND(SUM(platform_fee_eur), 2) AS platform_fee_eur,
            ROUND(SUM(net_payout_eur), 2) AS net_revenue_eur,
            ROUND(AVG(gross_fare_eur), 2) AS avg_trip_fare_eur,
            ROUND(SUM(duration_minutes) / 60.0, 2) AS active_hours
        FROM trips
        """
    ).fetchone()

    recon = conn.execute(
        """
        SELECT
            ROUND(SUM(fuel_cost_eur), 2) AS total_fuel_eur,
            ROUND(SUM(in_trip_toll_eur + deadhead_toll_cost_eur), 2) AS total_tolls_eur,
            ROUND(SUM(deadhead_toll_cost_eur), 2) AS deadhead_tolls_eur,
            ROUND(SUM(maintenance_cost_eur), 2) AS total_maint_eur,
            ROUND(SUM(driver_net_pay_eur), 2) AS total_driver_pay_eur,
            ROUND(SUM(operator_margin_eur), 2) AS total_operator_margin_eur,
            SUM(has_discrepancy) AS discrepancy_count
        FROM settlements
        """
    ).fetchone()

    top_drivers = conn.execute(
        """
        SELECT
            s.driver_id,
            d.settlement_model,
            SUM(s.trip_count) AS trips,
            ROUND(SUM(s.net_platform_payout_eur), 2) AS net_rev_eur,
            ROUND(SUM(s.driver_net_pay_eur), 2) AS driver_pay_eur,
            ROUND(SUM(s.operator_margin_eur), 2) AS margin_eur
        FROM settlements s
        JOIN drivers d ON s.driver_id = d.driver_id
        GROUP BY s.driver_id, d.settlement_model
        ORDER BY net_rev_eur DESC
        LIMIT 8
        """
    ).fetchall()

    top_vehicles = conn.execute(
        """
        SELECT
            t.vehicle_id,
            v.plate_code,
            v.fuel_type,
            COUNT(*) AS trips,
            ROUND(SUM(t.net_payout_eur), 2) AS net_rev_eur,
            ROUND(SUM(t.distance_km), 1) AS total_km
        FROM trips t
        JOIN vehicles v ON t.vehicle_id = v.vehicle_id
        GROUP BY t.vehicle_id, v.plate_code, v.fuel_type
        ORDER BY net_rev_eur DESC
        LIMIT 8
        """
    ).fetchall()

    discrepancies = conn.execute(
        """
        SELECT iso_week, driver_id, discrepancy_eur, discrepancy_reason_code
        FROM settlements
        WHERE has_discrepancy = 1
        ORDER BY iso_week, driver_id
        """
    ).fetchall()

    conn.close()

    net_rev = kpis["net_revenue_eur"] or 0.0
    op_margin = recon["total_operator_margin_eur"] or 0.0
    margin_pct = round((op_margin / net_rev) * 100.0, 2) if net_rev else 0.0
    hourly_rev = round(net_rev / kpis["active_hours"], 2) if kpis["active_hours"] else 0.0

    # Console report
    print("=== TVDE FLEETFLOW — MONTHLY KPI REPORT (2026-11-02 to 2026-11-29) ===")
    print(f"Total Trips              : {kpis['total_trips']}")
    print(f"Gross Fare               : EUR {kpis['gross_fare_eur']:.2f}")
    print(f"Platform Fees            : EUR {kpis['platform_fee_eur']:.2f}")
    print(f"Net Fleet Revenue        : EUR {net_rev:.2f}")
    print(f"Avg Trip Fare            : EUR {kpis['avg_trip_fare_eur']:.2f}")
    print(f"Avg Hourly Earnings      : EUR {hourly_rev:.2f}/hr")
    print(f"Total Fuel (Prio)        : EUR {recon['total_fuel_eur']:.2f}")
    print(f"Total Tolls (Via Verde)  : EUR {recon['total_tolls_eur']:.2f} (Deadhead: EUR {recon['deadhead_tolls_eur']:.2f})")
    print(f"Maintenance / Wash       : EUR {recon['total_maint_eur']:.2f}")
    print(f"Driver Net Payouts       : EUR {recon['total_driver_pay_eur']:.2f}")
    print(f"Operator Net Margin      : EUR {op_margin:.2f} ({margin_pct:.2f}%)")
    print(f"Discrepancies (>EUR 0.05): {recon['discrepancy_count']}")

    # Self-contained HTML Dashboard
    driver_rows = "\n".join(
        f"<tr><td>{html.escape(r['driver_id'])}</td><td>{html.escape(r['settlement_model'])}</td>"
        f"<td>{r['trips']}</td><td>EUR {r['net_rev_eur']:.2f}</td>"
        f"<td>EUR {r['driver_pay_eur']:.2f}</td><td>EUR {r['margin_eur']:.2f}</td></tr>"
        for r in top_drivers
    )
    vehicle_rows = "\n".join(
        f"<tr><td>{html.escape(r['vehicle_id'])}</td><td>{html.escape(r['plate_code'])}</td>"
        f"<td>{html.escape(r['fuel_type'])}</td><td>{r['trips']}</td>"
        f"<td>{r['total_km']:.1f} km</td><td>EUR {r['net_rev_eur']:.2f}</td></tr>"
        for r in top_vehicles
    )
    disc_rows = "\n".join(
        f"<tr><td>{html.escape(r['iso_week'])}</td><td>{html.escape(r['driver_id'])}</td>"
        f"<td>EUR {r['discrepancy_eur']:.2f}</td><td>{html.escape(r['discrepancy_reason_code'])}</td></tr>"
        for r in discrepancies
    ) or "<tr><td colspan='4'>No discrepancies exceeding EUR 0.05</td></tr>"

    dashboard_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>TVDE FleetFlow — Synthetic Operations Dashboard</title>
  <style>
    :root {{ --ink: #111827; --muted: #6B7280; --border: #D1D5DB; --surface: #F9FAFB; --bg: #FFFFFF; }}
    * {{ box-sizing: border-box; }}
    body {{ font-family: "Inter", "Segoe UI", Arial, sans-serif; color: var(--ink); background: var(--bg); margin: 0; padding: 32px 24px; }}
    .wrap {{ max-width: 1080px; margin: 0 auto; }}
    header {{ border-bottom: 2px solid var(--ink); padding-bottom: 16px; margin-bottom: 24px; }}
    h1 {{ margin: 0 0 4px; font-size: 24px; }}
    .sub {{ margin: 0; font-size: 13px; color: var(--muted); }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; margin-bottom: 28px; }}
    .card {{ background: var(--surface); border: 1px solid var(--border); border-top: 3px solid var(--ink); padding: 14px 16px; }}
    .card-label {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin-bottom: 6px; }}
    .card-val {{ font-size: 20px; font-weight: 700; }}
    h2 {{ font-size: 13px; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1px solid var(--border); padding-bottom: 6px; margin: 28px 0 12px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-bottom: 20px; }}
    th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }}
    th {{ background: var(--surface); font-weight: 600; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>TVDE FleetFlow — Synthetic Fleet P&amp;L &amp; Reconciliation</h1>
      <p class="sub">Period: 2026-11-02 to 2026-11-29 (4 ISO Weeks) | Seed: 42 | Synthetic IDs Only</p>
    </header>

    <section class="grid">
      <div class="card"><div class="card-label">Total Trips</div><div class="card-val">{kpis['total_trips']}</div></div>
      <div class="card"><div class="card-label">Net Fleet Revenue</div><div class="card-val">EUR {net_rev:,.2f}</div></div>
      <div class="card"><div class="card-label">Operator Net Margin</div><div class="card-val">EUR {op_margin:,.2f} ({margin_pct:.1f}%)</div></div>
      <div class="card"><div class="card-label">Avg Hourly Earnings</div><div class="card-val">EUR {hourly_rev:.2f}/hr</div></div>
      <div class="card"><div class="card-label">Discrepancies (&gt; EUR 0.05)</div><div class="card-val">{recon['discrepancy_count']}</div></div>
    </section>

    <h2>Monthly Fleet P&amp;L Breakdown</h2>
    <table>
      <tr><th>Line Item</th><th>Amount (EUR)</th></tr>
      <tr><td>Gross Passenger Fares</td><td>EUR {kpis['gross_fare_eur']:,.2f}</td></tr>
      <tr><td>Platform Commissions (Uber / Bolt)</td><td>-EUR {kpis['platform_fee_eur']:,.2f}</td></tr>
      <tr><td><strong>Net Fleet Revenue (incl. Tips &amp; Toll Reimb.)</strong></td><td><strong>EUR {net_rev:,.2f}</strong></td></tr>
      <tr><td>Driver Net Payouts</td><td>-EUR {recon['total_driver_pay_eur']:,.2f}</td></tr>
      <tr><td>Fuel &amp; EV Charging (Prio)</td><td>-EUR {recon['total_fuel_eur']:,.2f}</td></tr>
      <tr><td>Deadhead Via Verde Tolls (Fleet Absorbed)</td><td>-EUR {recon['deadhead_tolls_eur']:,.2f}</td></tr>
      <tr><td>Maintenance &amp; Car Wash (Auchan)</td><td>-EUR {recon['total_maint_eur']:,.2f}</td></tr>
      <tr><td><strong>Operator Net Margin</strong></td><td><strong>EUR {op_margin:,.2f}</strong></td></tr>
    </table>

    <h2>Flagged Settlement Discrepancies (&gt; EUR 0.05)</h2>
    <table>
      <tr><th>ISO Week</th><th>Driver ID</th><th>Variance</th><th>Reason Code</th></tr>
      {disc_rows}
    </table>

    <h2>Top Drivers by Net Revenue</h2>
    <table>
      <tr><th>Driver ID</th><th>Model</th><th>Trips</th><th>Net Revenue</th><th>Driver Pay</th><th>Operator Margin</th></tr>
      {driver_rows}
    </table>

    <h2>Top Vehicles by Net Revenue</h2>
    <table>
      <tr><th>Vehicle ID</th><th>Plate</th><th>Fuel</th><th>Trips</th><th>Distance</th><th>Net Revenue</th></tr>
      {vehicle_rows}
    </table>
  </div>
</body>
</html>
"""
    html_path.write_text(dashboard_html, encoding="utf-8")
    print(f"Dashboard written to {html_path}")


if __name__ == "__main__":
    main()
