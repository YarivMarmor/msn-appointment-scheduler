"""MSN Appointment Scheduler – web preview of v1.0.2."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import altair as alt
import pandas as pd
import streamlit as st
from appointment_scheduler import Distribution, SchedulerConfig
from web_model import RUN_MODES, MAX_CELLS, MAX_DURATION, parse_empirical, run_schedule, schedule_rows, schedule_csv

st.set_page_config(page_title="MSN Appointment Scheduler", page_icon="📅", layout="wide")
st.title("MSN Appointment Scheduler")
st.caption("Multi-server numerical-based appointment scheduling · Web preview of desktop v1.0.2")
st.markdown("B. Shnits, I. Bendavid & Y. N. Marmor · [Research paper (Omega, 2020)](https://doi.org/10.1016/j.omega.2019.08.002)")
st.warning("Research and teaching only. This is not a clinically validated scheduling system. Use synthetic or non-identifiable aggregate inputs only; entered parameters and uploaded durations are processed on Streamlit's servers. Do not upload patient names, IDs or clinical records.")

if "saved_result" not in st.session_state:
    st.session_state.saved_result = None

with st.sidebar:
    st.header("Simulation parameters")
    distribution = Distribution(st.selectbox("Service-time distribution", [d.value for d in Distribution], key="distribution"))
    normal_mean, normal_sd, uniform_low, uniform_high = 30., 6., 10., 20.
    data = None
    if distribution == Distribution.NORMAL:
        normal_mean = st.number_input("Mean μ [min]", 0., MAX_DURATION, 30.)
        normal_sd = st.number_input("SD σ [min]", 0.000001, MAX_DURATION, 6., format="%.6g")
    elif distribution == Distribution.UNIFORM:
        uniform_low = st.number_input("Lower bound a [min]", 0., MAX_DURATION, 10.)
        uniform_high = st.number_input("Upper bound b [min]", 0., MAX_DURATION, 20.)
    else:
        st.caption("Empirical data: UTF-8 TXT, one nonnegative service duration per line, in minutes. Do not include timestamps or identifiers.")
        upload = st.file_uploader("Empirical service durations", type=["txt"])
        if upload is not None:
            data = upload.getvalue()
    appointments = st.number_input("Appointments per server", 1, 500, 5)
    servers = st.number_input("Number of servers", 1, 50, 3)
    start = st.number_input("Start of day [hour]", 0., 24., 7., step=0.25)
    qos = st.number_input("QoS target P(wait ≤ T)", 0., 0.999999, 0.8, format="%.6f", step=0.01)
    wait = st.number_input("Allowed waiting time T [min]", 0., MAX_DURATION, 0.)
    no_show = st.number_input("Probability of no-show", 0., 0.999999, 0.1, format="%.6f", step=0.01)
    mode = st.selectbox("Running mode", list(RUN_MODES), format_func=lambda m: f"{m} ({RUN_MODES[m]:,})")
    instances = RUN_MODES[mode]
    seed = st.number_input("Random seed", 0, 2**32-1, 42, step=1, help="Change the seed for a different simulated sample; use the same seed to reproduce a run.")
    n = appointments * servers
    st.caption(f"{n:,} appointments · {instances:,} simulations · {n*instances:,} of {MAX_CELLS:,} permitted cells")
    over_limit = n*instances > MAX_CELLS
    if over_limit:
        st.error("Reduce appointments, servers or simulation count.")
    calculate = st.button("Calculate schedule", type="primary", width="stretch", disabled=over_limit)
    clear = st.button("Clear result", width="stretch")
    if clear:
        st.session_state.saved_result = None

# Preserve a result only for the exact inputs that produced it. Bytes never leave session memory by app code.
signature = (distribution, normal_mean, normal_sd, uniform_low, uniform_high, data, appointments, servers, start, qos, wait, no_show, instances, seed)
if st.session_state.saved_result and st.session_state.saved_result[0] != signature:
    st.session_state.saved_result = None
if calculate:
    try:
        empirical = None
        if distribution == Distribution.EMPIRICAL:
            if data is None:
                raise ValueError("Select an empirical TXT file before calculating.")
            empirical = parse_empirical(data)
        cfg = SchedulerConfig(appointments_per_server=appointments, servers=servers, start_hour=start,
                              qos=qos, allowed_wait_min=wait, no_show_probability=no_show,
                              distribution=distribution, normal_mean=normal_mean, normal_sd=normal_sd,
                              uniform_low=uniform_low, uniform_high=uniform_high,
                              instances=instances, seed=seed, empirical_values=empirical)
        with st.spinner("Running Monte Carlo simulation…"):
            result = run_schedule(cfg)
        st.session_state.saved_result = (signature, cfg, result)
    except (ValueError, ArithmeticError) as exc:
        st.session_state.saved_result = None
        st.error(str(exc))

if st.session_state.saved_result is None:
    st.info("Set the simulation parameters in the sidebar and choose Calculate schedule. The default inputs match the desktop example; the web preview uses a fixed seed for reproducibility.")
else:
    _, cfg, result = st.session_state.saved_result
    rows = schedule_rows(result)
    frame = pd.DataFrame(rows)
    a,b,c = st.columns(3)
    a.metric("Appointments", len(rows))
    b.metric("Simulations", f"{cfg.instances:,}")
    c.metric("Random seed", str(cfg.seed))
    if (result.slot_min[:-1] < 0).any() or (result.appointment_time_min < cfg.start_hour*60).any():
        st.warning("The unchanged legacy algorithm returned decreasing times or a time before the configured start. Review the schedule; this preview has not reordered or clamped it.")
    tab, graphs = st.tabs(["Appointment table", "Graphs"])
    with tab:
        st.dataframe(frame, hide_index=True, width="stretch",
            column_config={"E[Service Level]":st.column_config.NumberColumn("E[Service Level] (legacy)", format="%.4f")})
        st.caption("Time is shown as a clock value with day offsets when needed, alongside unwrapped minutes since day zero. E[Slot] is blank for the final appointment.")
        st.download_button("Export schedule to CSV", schedule_csv(result,cfg), "msn_appointment_schedule.csv", "text/csv")
    with graphs:
        frame["Time [hour from day 0]"] = frame["Time [min from day 0]"] / 60
        metric = st.selectbox("Graph indicator", ["Time [hour from day 0]", "E[Delay]", "E[Slot]", "E[Service Level]", "avg Duration"])
        units = {"Time [hour from day 0]":"Scheduled time (hour from day 0)", "E[Delay]":"Expected delay (min)", "E[Slot]":"Expected slot (min)", "E[Service Level]":"Reported service level (fraction)", "avg Duration":"Average duration (min)"}
        graph_data = frame[["Appointment",metric]].rename(columns={metric:"value"}).dropna()
        chart = alt.Chart(graph_data).mark_line(point=True).encode(
            x=alt.X("Appointment:Q", title="Appointment number", scale=alt.Scale(zero=False)),
            y=alt.Y("value:Q", title=units[metric], scale=alt.Scale(zero=False)),
            tooltip=["Appointment:Q",alt.Tooltip("value:Q", title=units[metric], format=".5g")],
        ).properties(height=340).interactive()
        st.altair_chart(chart,width="stretch")
        st.caption("Reported service level and delay follow the original v1.0.2 implementation. In particular, its service-level statistic uses readiness after the scheduled time and is not independently verified as P(wait ≤ T) for positive T.")

with st.expander("Method, citation and limitations"):
    st.markdown("Shnits, B., Bendavid, I., & Marmor, Y. N. (2020). An appointment scheduling policy for healthcare systems with parallel servers and pre-determined quality of service. *Omega*, 97, 102095. [Article DOI](https://doi.org/10.1016/j.omega.2019.08.002).")
    st.markdown("[GitHub repository and Windows application](https://github.com/YarivMarmor/msn-appointment-scheduler) · [Archived software DOI](https://doi.org/10.5281/zenodo.23326640). The web preview is not a new archived release.")
    st.markdown("The original Monte Carlo engine is unchanged, including its legacy empirical interpolation (last observation issue documented in the core). The cloud preview limits appointment × simulation cells to 2 million, duration inputs to 100,000 minutes, servers to 50 and appointments per server to 500. Uploaded TXT data is limited to 2 MB / 100,000 durations. Results are kept in the current session, not intentionally saved to disk by the app. Do not rely on the tool to schedule real patients without independent review.")
