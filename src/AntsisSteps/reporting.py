"""Scenario classification and durable CSV reports; no instrument I/O."""
from datetime import datetime
from pathlib import Path
import csv
import os
import re
import uuid

from AntsisSteps.graphical_report import render_html

MODEL_SCENARIOS = {
    "DMM-01": "normal",
    "DMM-FAIL5V": "fail_5v",
    "DMM-FAIL3V3": "fail_3v3",
    "DMM-TIMEOUT": "timeout",
    "DMM-CUSTOM": "custom",
    "DMM-FAILBOTH": "fail_both",
    "DMM-UNSTABLE": "unstable",
}
FIELDS = [
    "timestamp", "scenario", "step", "measured_value", "unit",
    "lower_limit", "upper_limit", "step_result", "overall_result",
    "error_message", "run_id", "serial_number",
    "requested_samples", "settling_time_s", "retry_limit", "retry_count", "retry_details",
    "nominal_value", "sample_count", "average", "minimum", "maximum",
    "deviation_pct", "out_of_limit_count", "sample_values",
]


def scenario_from_dmm(identity="", address=""):
    """Identify a simulation configuration without deciding PASS/FAIL."""
    parts = str(identity).strip().split(",")
    if len(parts) >= 2:
        if parts[0].upper() != "ANTSIM":
            return "custom"
        return MODEL_SCENARIOS.get(parts[1].upper(), "custom")
    port = re.search(r"::(2000[3-9])::SOCKET$", str(address).upper())
    if port:
        return {"20003": "normal", "20004": "fail_5v",
                "20005": "fail_3v3", "20006": "timeout", "20007": "custom",
                "20008": "fail_both", "20009": "unstable"}[port.group(1)]
    return "custom"


def now():
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


def write_report(rows, scenario, overall, report_directory="", *, automated=False,
                 serial="", requested_samples="", settling="", retry_limit=""):
    """Same-ID CSV/HTML reports; CLI stable names, GUI uniquely named by DUT."""
    environment_dir = os.environ.get("ANTSIM_RESULTS_DIR")
    preferred_dir = environment_dir if automated else report_directory or environment_dir
    directory = Path(preferred_dir or report_directory or Path.home() / "Documents" / "Antsis-TestResults")
    directory.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f") + "_" + uuid.uuid4().hex[:8]
    stem = re.sub(r"[^A-Za-z0-9_-]", "_", str(scenario)) or "custom"
    serial_slug = re.sub(r"[^A-Za-z0-9_-]", "_", serial)[:48] or "unknown"
    filename = stem + ".csv" if automated else f"{stem}_{serial_slug}_{run_id}.csv"
    path = directory / filename
    html_path = path.with_suffix(".html")
    temp = path.with_suffix(".csv.tmp")
    html_temp = path.with_suffix(".html.tmp")
    # Escape a serial that could be interpreted as an Excel formula (invalid
    # serial numbers can still occur in an ERROR report).
    safe_serial = "'" + serial if serial.startswith(("=", "+", "-", "@")) else serial
    try:
        html_temp.write_text(render_html(rows, scenario, overall, serial, run_id,
                                        requested_samples, settling, retry_limit), encoding="utf-8")
        with temp.open("w", newline="", encoding="utf-8-sig") as report:
            writer = csv.DictWriter(report, fieldnames=FIELDS)
            writer.writeheader()
            for row in rows:
                writer.writerow({**row, "scenario": scenario, "overall_result": overall,
                                 "run_id": run_id, "serial_number": safe_serial,
                                 "requested_samples": requested_samples,
                                 "settling_time_s": settling, "retry_limit": retry_limit})
        html_temp.replace(html_path)
        try:
            temp.replace(path)
        except Exception:
            html_path.unlink(missing_ok=True)
            raise
    finally:
        temp.unlink(missing_ok=True)
        html_temp.unlink(missing_ok=True)
    return path
