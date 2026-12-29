"""Console KPI report, SCADA dark-theme HTML dashboard, and SVG screenshot generator (stdlib only)."""

import html
import sqlite3
from pathlib import Path


def build_svg(kpis: dict, daily: list, alarms_by_mod: list) -> str:
    """Render a crisp 1200x720 SCADA SVG dashboard capture with real simulated KPIs."""
    max_tonnes = max((d["wb_tonnes"] for d in daily), default=1.0)
    bar_svg = []
    for idx, d in enumerate(daily):
        x = 64 + idx * 96
        h = int((d["wb_tonnes"] / max_tonnes) * 180)
        y = 540 - h
        day_lbl = d["shift_date"][5:]
        bar_svg.append(
            f'<rect x="{x}" y="{y}" width="56" height="{h}" rx="3" fill="#F59E0B"/>'
            f'<text x="{x + 28}" y="{y - 8}" fill="#E5E7EB" font-size="11" text-anchor="middle" font-family="monospace">{d["wb_tonnes"]:.0f}t</text>'
            f'<text x="{x + 28}" y="562" fill="#9CA3AF" font-size="11" text-anchor="middle" font-family="monospace">{day_lbl}</text>'
        )

    alarm_svg = []
    for idx, a in enumerate(alarms_by_mod[:5]):
        y = 390 + idx * 36
        alarm_svg.append(
            f'<rect x="760" y="{y}" width="380" height="28" rx="3" fill="#1F2937"/>'
            f'<text x="774" y="{y + 18}" fill="#E5E7EB" font-size="12" font-family="monospace">{html.escape(a["module"])}</text>'
            f'<text x="1126" y="{y + 18}" fill="#F59E0B" font-size="12" text-anchor="end" font-family="monospace">{a["cnt"]} alarms ({a["crit"]} CRIT)</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="720" viewBox="0 0 1200 720">
  <rect width="1200" height="720" fill="#0B1117"/>
  <rect x="24" y="24" width="1152" height="76" rx="4" fill="#111827" stroke="#374151"/>
  <circle cx="52" cy="62" r="7" fill="#10B981"/>
  <text x="72" y="57" fill="#F9FAFB" font-size="20" font-weight="bold" font-family="Segoe UI, Arial, sans-serif">SMART QUARRY MANAGEMENT — SCADA DIGITAL TWIN</text>
  <text x="72" y="80" fill="#9CA3AF" font-size="12" font-family="monospace">TAIMET Heritage Architecture | Week: 2026-11-16 to 2026-11-22 | Seed: 42 | Synthetic Telemetry</text>

  <!-- KPI Cards Row -->
  <rect x="24" y="120" width="218" height="106" rx="4" fill="#111827" stroke="#F59E0B" stroke-width="1.5"/>
  <text x="40" y="148" fill="#9CA3AF" font-size="11" font-family="Segoe UI, Arial, sans-serif">DISPATCHED TONNAGE</text>
  <text x="40" y="186" fill="#F9FAFB" font-size="26" font-weight="bold" font-family="monospace">{kpis['wb_tonnes']:,.1f} t</text>
  <text x="40" y="208" fill="#10B981" font-size="11" font-family="monospace">{kpis['wb_trips']} weighbridge gates</text>

  <rect x="257" y="120" width="218" height="106" rx="4" fill="#111827" stroke="#374151"/>
  <text x="273" y="148" fill="#9CA3AF" font-size="11" font-family="Segoe UI, Arial, sans-serif">CONVEYOR UPTIME</text>
  <text x="273" y="186" fill="#10B981" font-size="26" font-weight="bold" font-family="monospace">{kpis['conv_uptime_pct']:.1f}%</text>
  <text x="273" y="208" fill="#9CA3AF" font-size="11" font-family="monospace">{kpis['conv_tonnes']:,.1f} t crushed</text>

  <rect x="490" y="120" width="218" height="106" rx="4" fill="#111827" stroke="#374151"/>
  <text x="506" y="148" fill="#9CA3AF" font-size="11" font-family="Segoe UI, Arial, sans-serif">ENERGY INTENSITY (PAC3200)</text>
  <text x="506" y="186" fill="#F59E0B" font-size="26" font-weight="bold" font-family="monospace">{kpis['kwh_per_tonne']:.2f} kWh/t</text>
  <text x="506" y="208" fill="#9CA3AF" font-size="11" font-family="monospace">{kpis['total_kwh']:,.0f} kWh | PF {kpis['avg_pf']:.3f}</text>

  <rect x="723" y="120" width="218" height="106" rx="4" fill="#111827" stroke="#374151"/>
  <text x="739" y="148" fill="#9CA3AF" font-size="11" font-family="Segoe UI, Arial, sans-serif">FUEL INTENSITY (RFID)</text>
  <text x="739" y="186" fill="#F9FAFB" font-size="26" font-weight="bold" font-family="monospace">{kpis['liters_per_tonne']:.2f} L/t</text>
  <text x="739" y="208" fill="#9CA3AF" font-size="11" font-family="monospace">{kpis['total_fuel_l']:,.1f} L diesel</text>

  <rect x="956" y="120" width="220" height="106" rx="4" fill="#111827" stroke="#EF4444" stroke-width="1.5"/>
  <text x="972" y="148" fill="#9CA3AF" font-size="11" font-family="Segoe UI, Arial, sans-serif">SCADA ALARMS FLAGGED</text>
  <text x="972" y="186" fill="#EF4444" font-size="26" font-weight="bold" font-family="monospace">{kpis['total_alarms']}</text>
  <text x="972" y="208" fill="#FCA5A5" font-size="11" font-family="monospace">{kpis['crit_alarms']} CRITICAL | {kpis['warn_alarms']} WARN</text>

  <!-- Daily Production Chart Panel -->
  <rect x="24" y="248" width="700" height="356" rx="4" fill="#111827" stroke="#374151"/>
  <text x="44" y="278" fill="#F9FAFB" font-size="13" font-weight="bold" font-family="Segoe UI, Arial, sans-serif">DAILY WEIGHBRIDGE DISPATCH (TONNES)</text>
  <line x1="48" y1="540" x2="700" y2="540" stroke="#374151"/>
  {"".join(bar_svg)}

  <!-- Alarm Breakdown Panel -->
  <rect x="740" y="248" width="436" height="356" rx="4" fill="#111827" stroke="#374151"/>
  <text x="760" y="278" fill="#F9FAFB" font-size="13" font-weight="bold" font-family="Segoe UI, Arial, sans-serif">SCADA ALARM SUMMARY BY MODULE</text>
  <text x="760" y="310" fill="#9CA3AF" font-size="12" font-family="monospace">Threshold Monitoring: Overload &gt;28t | Jam | PF &lt;0.85</text>
  <text x="760" y="330" fill="#9CA3AF" font-size="12" font-family="monospace">Peak &gt;420kW | Tare Drift &gt;0.40t | Fuel Spike &gt;180L</text>
  {"".join(alarm_svg)}

  <!-- Footer -->
  <rect x="24" y="624" width="1152" height="72" rx="4" fill="#111827" stroke="#374151"/>
  <text x="44" y="656" fill="#E5E7EB" font-size="12" font-family="monospace">PROTOCOLS: WEIGHBRIDGE LOADCELL | RFID/BT GATE | CONVEYOR T/H | RFID FUEL | SIEMENS PAC3200 MODBUS</text>
  <text x="44" y="678" fill="#9CA3AF" font-size="11" font-family="monospace">Generated by app/report.py from SQLite quarry.db (100% synthetic digital-twin telemetry)</text>
</svg>"""


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    db_path = base_dir / "quarry.db"
    html_path = base_dir / "index.html"
    svg_dir = base_dir.parent / "screenshots"
    svg_dir.mkdir(parents=True, exist_ok=True)
    svg_path = svg_dir / "dashboard.svg"

    if not db_path.exists():
        raise FileNotFoundError(f"Missing {db_path}. Run simulate.py first.")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    wb = conn.execute("SELECT COUNT(*) AS trips, ROUND(SUM(net_tonnes), 2) AS tonnes FROM weighbridge_events").fetchone()
    conv = conn.execute(
        """
        SELECT
            COUNT(*) AS total_intervals,
            SUM(CASE WHEN belt_status = 'RUNNING' THEN 1 ELSE 0 END) AS running_intervals,
            ROUND(SUM(tonnes_15m), 2) AS tonnes,
            ROUND(AVG(CASE WHEN belt_status = 'RUNNING' THEN throughput_tph END), 2) AS avg_tph
        FROM conveyor_telemetry
        """
    ).fetchone()
    fuel = conn.execute("SELECT COUNT(*) AS fills, ROUND(SUM(liters), 2) AS liters FROM fuel_dispense").fetchone()
    energy = conn.execute(
        "SELECT ROUND(SUM(kwh_interval), 2) AS kwh, ROUND(AVG(power_factor), 3) AS avg_pf, ROUND(MAX(active_power_kw), 2) AS peak_kw FROM energy_pac3200"
    ).fetchone()
    alarms_tot = conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN severity = 'CRITICAL' THEN 1 ELSE 0 END) AS crit,
            SUM(CASE WHEN severity = 'WARNING' THEN 1 ELSE 0 END) AS warn
        FROM anomalies
        """
    ).fetchone()

    daily = conn.execute(
        """
        SELECT shift_date, COUNT(*) AS trips, ROUND(SUM(net_tonnes), 2) AS wb_tonnes
        FROM weighbridge_events
        GROUP BY shift_date
        ORDER BY shift_date
        """
    ).fetchall()

    alarms_by_mod = conn.execute(
        """
        SELECT module, COUNT(*) AS cnt, SUM(CASE WHEN severity = 'CRITICAL' THEN 1 ELSE 0 END) AS crit
        FROM anomalies
        GROUP BY module
        ORDER BY cnt DESC
        """
    ).fetchall()

    recent_alarms = conn.execute(
        "SELECT alarm_id, timestamp_utc, module, severity, alarm_code, description, metric_value FROM anomalies ORDER BY timestamp_utc DESC LIMIT 12"
    ).fetchall()

    conn.close()

    wb_tonnes = wb["tonnes"] or 0.0
    conv_tonnes = conv["tonnes"] or 0.0
    uptime_pct = (conv["running_intervals"] / conv["total_intervals"]) * 100.0 if conv["total_intervals"] else 0.0
    kwh_per_t = (energy["kwh"] / conv_tonnes) if conv_tonnes else 0.0
    liters_per_t = (fuel["liters"] / wb_tonnes) if wb_tonnes else 0.0

    kpis = {
        "wb_trips": wb["trips"],
        "wb_tonnes": wb_tonnes,
        "conv_tonnes": conv_tonnes,
        "conv_uptime_pct": uptime_pct,
        "avg_tph": conv["avg_tph"] or 0.0,
        "total_fuel_l": fuel["liters"] or 0.0,
        "liters_per_tonne": liters_per_t,
        "total_kwh": energy["kwh"] or 0.0,
        "kwh_per_tonne": kwh_per_t,
        "avg_pf": energy["avg_pf"] or 0.0,
        "peak_kw": energy["peak_kw"] or 0.0,
        "total_alarms": alarms_tot["total"],
        "crit_alarms": alarms_tot["crit"],
        "warn_alarms": alarms_tot["warn"],
    }

    print("=== SMART QUARRY MANAGEMENT — WEEKLY SCADA KPI REPORT ===")
    print(f"Dispatched Tonnage       : {kpis['wb_tonnes']:,.2f} t ({kpis['wb_trips']} trucks)")
    print(f"Conveyor Crushed Output  : {kpis['conv_tonnes']:,.2f} t (Uptime: {kpis['conv_uptime_pct']:.2f}%, Avg: {kpis['avg_tph']:.1f} T/H)")
    print(f"Energy (Siemens PAC3200) : {kpis['total_kwh']:,.2f} kWh ({kpis['kwh_per_tonne']:.2f} kWh/t, Avg PF: {kpis['avg_pf']:.3f}, Peak: {kpis['peak_kw']:.1f} kW)")
    print(f"Fuel (RFID Diesel)       : {kpis['total_fuel_l']:,.2f} L ({kpis['liters_per_tonne']:.2f} L/t)")
    print(f"SCADA Anomalies Flagged  : {kpis['total_alarms']} ({kpis['crit_alarms']} CRITICAL, {kpis['warn_alarms']} WARNING)")

    # Write SVG screenshot
    svg_path.write_text(build_svg(kpis, [dict(d) for d in daily], [dict(a) for a in alarms_by_mod]), encoding="utf-8")

    # Write Dark SCADA HTML Dashboard
    daily_rows = "\n".join(
        f"<tr><td>{html.escape(d['shift_date'])}</td><td>{d['trips']}</td><td>{d['wb_tonnes']:,.2f} t</td></tr>"
        for d in daily
    )
    alarm_rows = "\n".join(
        f"<tr><td>{html.escape(a['alarm_id'])}</td><td>{html.escape(a['timestamp_utc'][:19])}</td>"
        f"<td>{html.escape(a['module'])}</td>"
        f"<td class='sev-{html.escape(a['severity']).lower()}'>{html.escape(a['severity'])}</td>"
        f"<td>{html.escape(a['alarm_code'])}</td><td>{html.escape(a['description'])}</td><td>{a['metric_value']}</td></tr>"
        for a in recent_alarms
    )

    scada_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Smart Quarry Management — SCADA Digital Twin</title>
  <style>
    :root {{ --bg: #0B1117; --panel: #111827; --border: #374151; --ink: #F9FAFB; --muted: #9CA3AF; --amber: #F59E0B; --green: #10B981; --red: #EF4444; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; padding: 28px 24px; background: var(--bg); color: var(--ink); font-family: "Segoe UI", Arial, sans-serif; }}
    .wrap {{ max-width: 1120px; margin: 0 auto; }}
    header {{ display: flex; justify-content: space-between; align-items: center; background: var(--panel); border: 1px solid var(--border); border-left: 4px solid var(--amber); padding: 16px 20px; margin-bottom: 20px; }}
    h1 {{ margin: 0 0 4px; font-size: 20px; letter-spacing: 0.03em; }}
    .sub {{ margin: 0; font-size: 12px; color: var(--muted); font-family: monospace; }}
    .led {{ display: inline-flex; align-items: center; gap: 8px; font-family: monospace; font-size: 12px; color: var(--green); }}
    .dot {{ width: 10px; height: 10px; border-radius: 50%; background: var(--green); display: inline-block; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin-bottom: 24px; }}
    .card {{ background: var(--panel); border: 1px solid var(--border); border-top: 3px solid var(--amber); padding: 14px 16px; }}
    .card--alarm {{ border-top-color: var(--red); }}
    .lbl {{ font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 6px; }}
    .val {{ font-size: 22px; font-weight: 700; font-family: monospace; }}
    .meta {{ font-size: 11px; color: var(--muted); font-family: monospace; margin-top: 4px; }}
    h2 {{ font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--amber); border-bottom: 1px solid var(--border); padding-bottom: 6px; margin: 24px 0 12px; }}
    table {{ width: 100%; border-collapse: collapse; background: var(--panel); font-size: 12.5px; font-family: monospace; margin-bottom: 20px; }}
    th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }}
    th {{ color: var(--muted); background: #0F172A; }}
    .sev-critical {{ color: var(--red); font-weight: 700; }}
    .sev-warning {{ color: var(--amber); font-weight: 700; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>SMART QUARRY MANAGEMENT — SCADA DIGITAL TWIN</h1>
        <p class="sub">TAIMET Heritage Architecture | Simulated Week: 2026-11-16 to 2026-11-22 | Seed: 42</p>
      </div>
      <div class="led"><span class="dot"></span>TELEMETRY ONLINE</div>
    </header>

    <section class="grid">
      <div class="card"><div class="lbl">Dispatched Tonnage</div><div class="val">{kpis['wb_tonnes']:,.1f} t</div><div class="meta">{kpis['wb_trips']} weighbridge gates</div></div>
      <div class="card"><div class="lbl">Conveyor Uptime</div><div class="val" style="color:var(--green)">{kpis['conv_uptime_pct']:.1f}%</div><div class="meta">{kpis['conv_tonnes']:,.1f} t crushed ({kpis['avg_tph']:.1f} T/H)</div></div>
      <div class="card"><div class="lbl">Energy Intensity (PAC3200)</div><div class="val" style="color:var(--amber)">{kpis['kwh_per_tonne']:.2f} kWh/t</div><div class="meta">{kpis['total_kwh']:,.0f} kWh | Avg PF {kpis['avg_pf']:.3f}</div></div>
      <div class="card"><div class="lbl">Fuel Intensity (RFID)</div><div class="val">{kpis['liters_per_tonne']:.2f} L/t</div><div class="meta">{kpis['total_fuel_l']:,.1f} L diesel</div></div>
      <div class="card card--alarm"><div class="lbl">SCADA Alarms</div><div class="val" style="color:var(--red)">{kpis['total_alarms']}</div><div class="meta">{kpis['crit_alarms']} CRITICAL | {kpis['warn_alarms']} WARN</div></div>
    </section>

    <h2>Daily Weighbridge Dispatch</h2>
    <table>
      <tr><th>Shift Date</th><th>Gate Events</th><th>Net Dispatched Tonnage</th></tr>
      {daily_rows}
    </table>

    <h2>Recent SCADA Anomalies &amp; Alarms</h2>
    <table>
      <tr><th>Alarm ID</th><th>Timestamp (UTC)</th><th>Module</th><th>Severity</th><th>Code</th><th>Description</th><th>Value</th></tr>
      {alarm_rows}
    </table>
  </div>
</body>
</html>
"""
    html_path.write_text(scada_html, encoding="utf-8")
    print(f"SCADA dashboard written to {html_path} and capture to {svg_path}")


if __name__ == "__main__":
    main()
