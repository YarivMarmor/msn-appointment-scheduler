"""Cloud-safe validation/export around the unchanged v1.0.2 scheduler."""
import csv
import io
import math
import numpy as np
from appointment_scheduler import Distribution, calculate_schedule
from appointment_scheduler.core import minutes_to_clock

RUN_MODES = {"Fast for exploration": 2_000, "Medium – for building trust": 10_000, "Extensive – for final result": 50_000}
MAX_CELLS = 2_000_000
MAX_OBSERVATIONS = 100_000
MAX_FILE_BYTES = 2_000_000
MAX_DURATION = 100_000.0 # minutes; limit cloud resource and extreme values

def parse_empirical(data):
    """Read the desktop format (one number per line), in memory."""
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("Empirical file must be at most 2 MB.")
    try:
        lines = data.decode("utf-8-sig").splitlines()
    except UnicodeDecodeError:
        raise ValueError("Use a UTF-8 text file with one number per line.") from None
    vals = []
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            value = float(line.strip())
        except ValueError:
            raise ValueError(f"Invalid numeric duration on line {i}.") from None
        if not math.isfinite(value) or not 0 <= value <= MAX_DURATION:
            raise ValueError(f"Duration on line {i} must be finite and between 0 and {MAX_DURATION:g} minutes.")
        vals.append(value)
        if len(vals) > MAX_OBSERVATIONS:
            raise ValueError("At most 100,000 empirical observations are supported.")
    if len(vals) < 2:
        raise ValueError("Enter at least two service durations.")
    return np.sort(np.asarray(vals, dtype=float))

def run_schedule(cfg):
    cfg.validate()
    if cfg.total_appointments * cfg.instances > MAX_CELLS:
        raise ValueError(f"Cloud preview allows {MAX_CELLS:,} appointment × simulation cells. Reduce appointments or iterations.")
    numeric = [cfg.start_hour, cfg.qos, cfg.allowed_wait_min, cfg.no_show_probability, cfg.normal_mean, cfg.normal_sd, cfg.uniform_low, cfg.uniform_high]
    if not all(math.isfinite(v) for v in numeric):
        raise ValueError("All parameters must be finite.")
    if cfg.distribution == Distribution.EMPIRICAL:
        vals = np.asarray(cfg.empirical_values)
        if not np.isfinite(vals).all() or np.any(vals > MAX_DURATION):
            raise ValueError("Empirical durations must be finite and within cloud bounds.")
    if any(v > MAX_DURATION for v in [cfg.allowed_wait_min, cfg.normal_mean, cfg.normal_sd, cfg.uniform_low, cfg.uniform_high]):
        raise ValueError("Durations exceed the cloud input bound.")
    return calculate_schedule(cfg)

def clock_label(minutes):
    # Desktop time formatting wraps at midnight; retain signed day information.
    rounded = round(float(minutes))
    day = rounded // (24*60)
    return f"{minutes_to_clock(minutes)}" + (f" (day {day:+d})" if day else "")

def schedule_rows(result):
    return [{**row, "Time":clock_label(row["Time"]), "Time [min from day 0]":row["Time"]} for row in result.as_rows()]

def schedule_csv(result, cfg):
    rows = [{**row, "Seed":cfg.seed, "Simulations":cfg.instances,
             "Servers":cfg.servers, "Appointments per server":cfg.appointments_per_server,
             "QoS target":cfg.qos, "Allowed wait [min]":cfg.allowed_wait_min,
             "No-show probability":cfg.no_show_probability,
             "Start hour":cfg.start_hour,
             "Normal mean [min]":cfg.normal_mean if cfg.distribution == Distribution.NORMAL else "",
             "Normal SD [min]":cfg.normal_sd if cfg.distribution == Distribution.NORMAL else "",
             "Uniform lower [min]":cfg.uniform_low if cfg.distribution == Distribution.UNIFORM else "",
             "Uniform upper [min]":cfg.uniform_high if cfg.distribution == Distribution.UNIFORM else "",
             "Empirical observation count":len(cfg.empirical_values) if cfg.distribution == Distribution.EMPIRICAL else ""} for row in schedule_rows(result)]
    f = io.StringIO(newline="")
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return f.getvalue().encode("utf-8-sig")
