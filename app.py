import streamlit as st
import pandas as pd
import numpy as np
import joblib
import plotly.express as px
import subprocess
import json
import os

st.set_page_config(
    page_title="NVMe Drive Health Monitor",
    page_icon="🖥️",
    layout="wide"
)

@st.cache_data
def load_data():
    return pd.read_csv("NVMe_Drive_Failure_Dataset.csv")

@st.cache_resource
def load_model():
    return joblib.load("model.pkl")

df = load_data()
model = load_model()

FEATURE_COLS = [
    'Power_On_Hours', 'Total_TBW_TB', 'Total_TBR_TB',
    'Temperature_C', 'Percent_Life_Used', 'Media_Errors',
    'Unsafe_Shutdowns', 'CRC_Errors', 'Read_Error_Rate',
    'Write_Error_Rate'
]

MODE_LABELS = {
    0: 'Healthy',
    1: 'Wear-out failure',
    2: 'Thermal failure',
    3: 'Power-related failure',
    4: 'Firmware / Controller failure',
    5: 'Early-life defect'
}

# Severity weights used for the multi-failure pie chart
# Higher weight = more critical failure mode
SEVERITY_WEIGHT = {
    2: 40,   # Thermal failure          — most urgent
    4: 30,   # Firmware / Controller    — high
    5: 20,   # Early-life defect        — medium-high
    3: 15,   # Power-related            — medium
    1: 10,   # Wear-out                 — plan replacement
}

def render_failure_pie(reasons):
    """Draw a Plotly pie chart for multi-failure breakdowns."""
    labels  = [r['label'] for r in reasons]
    weights = [SEVERITY_WEIGHT.get(r['mode'], 10) for r in reasons]
    total   = sum(weights)
    pcts    = [round(w / total * 100, 1) for w in weights]

    color_map = {
        'Thermal failure':              '#E24B4A',
        'Firmware / Controller failure':'#FF8C42',
        'Early-life defect':            '#378ADD',
        'Power-related failure':        '#BA7517',
        'Wear-out failure':             '#6C757D',
    }
    colors = [color_map.get(l, '#AAAAAA') for l in labels]

    fig = px.pie(
        names=labels,
        values=weights,
        color=labels,
        color_discrete_map=color_map,
        title="Failure contribution by severity",
        hole=0.45,
    )
    fig.update_traces(
        textinfo='label+percent',
        hovertemplate='<b>%{label}</b><br>Severity share: %{percent}<extra></extra>',
        marker=dict(colors=colors, line=dict(color='#ffffff', width=2))
    )
    fig.update_layout(
        height=360,
        showlegend=True,
        legend=dict(orientation='v', x=1.02, y=0.5),
        margin=dict(t=50, b=20, l=20, r=20),
        annotations=[dict(
            text=f"<b>{len(reasons)}<br>issues</b>",
            x=0.5, y=0.5, font_size=16, showarrow=False
        )]
    )
    st.plotly_chart(fig, use_container_width=True)
    # Caption explaining the highest contributor
    top = max(reasons, key=lambda r: SEVERITY_WEIGHT.get(r['mode'], 0))
    top_pct = round(SEVERITY_WEIGHT.get(top['mode'], 0) / total * 100, 1)
    st.caption(f"🔺 **{top['label']}** is the primary concern, contributing **{top_pct}%** of the combined severity score.")


def render_suggestions(reasons):
    """Render actionable fix suggestions for each triggered failure mode."""
    import time

    st.markdown("###  Recommended Actions")

    for r in reasons:
        mode = r['mode']

        # ── THERMAL ──────────────────────────────────────────────────────────
        if mode == 2:
            with st.expander(" Fix: Thermal failure — steps to cool your drive", expanded=True):
                st.markdown("""
**Your drive is overheating. Follow these steps immediately:**

1.  **Check background apps** — Open Task Manager (`Ctrl + Shift + Esc`) → sort by CPU. Close anything above 10% that you don't need.
2.  **Clean your vents** — Dust buildup is the #1 cause of NVMe overheating. Use compressed air on laptop vents.
3.  **Check power plan** — Go to *Settings → Power & Sleep → Additional power settings* → switch to **Balanced** (not High Performance).
4.  **Throttle intensive tasks** — Pause any active video exports, large file copies, or game installs.
5.  **Check with HWMonitor or CrystalDiskInfo** — These free tools show live drive temps and will confirm if the issue persists after the above steps.
""")
                st.info(" **Tip:** NVMe drives should stay below 60°C under load. Above 70°C causes throttling and permanent degradation.")

                st.markdown("**Simulated processes currently stressing your drive:**")
                sim_procs = [
                    ("SearchIndexer.exe",  "18%", "342 MB"),
                    ("OneDrive.exe",       "12%", "210 MB"),
                    ("MsMpEng.exe",         "9%", "180 MB"),
                    ("steam.exe",           "7%", "512 MB"),
                ]
                proc_df = pd.DataFrame(sim_procs, columns=["Process", "CPU", "Memory"])
                st.dataframe(proc_df, hide_index=True, use_container_width=True)
                st.caption("⚠️ This is a simulated list for demo purposes. Open Task Manager for your real processes.")

        # ── WEAR-OUT ─────────────────────────────────────────────────────────
        elif mode == 1:
            with st.expander(" Fix: Wear-out failure — backup & replace", expanded=True):
                st.markdown("""
**Your drive's flash memory is near end-of-life. Back up everything now.**
""")
                if st.button(" Simulate: Start Auto Backup & Shutdown", key=f"backup_btn_{mode}"):
                    prog = st.progress(0)
                    status = st.empty()
                    steps = [
                        (10,  " Scanning Documents folder..."),
                        (25,  " Backing up Photos & Videos..."),
                        (45,  "  Backing up Desktop files..."),
                        (60,  "  Backing up AppData & Settings..."),
                        (80,  "  Uploading to OneDrive backup..."),
                        (95,  "  Backup complete. Preparing shutdown..."),
                        (100, "  Initiating safe system shutdown in 10 seconds..."),
                    ]
                    for pct, msg in steps:
                        prog.progress(pct)
                        status.warning(msg)
                        time.sleep(0.6)
                    st.error("🔴 **DEMO:** System would shut down now. In a real scenario, `os.system('shutdown /s /t 10')` would execute.")
                    st.balloons()

                st.markdown("""
**Next steps after backup:**
1.  Order a replacement NVMe drive (same form factor — check M.2 2280 vs 2242).
2.  Use **Macrium Reflect Free** or **Clonezilla** to clone your drive before it fails completely.
3.  Do NOT write new data to this drive — reads are still safer than writes at this stage.
""")
                st.info(" **Tip:** At 80%+ life used, most drives have weeks to months left — but failure can be sudden. Don't delay.")

        # ── FIRMWARE / CONTROLLER ─────────────────────────────────────────────
        elif mode == 4:
            with st.expander(" Fix: Firmware / Controller failure — diagnostics", expanded=True):
                st.markdown("""
**Media errors indicate possible firmware corruption or a failing controller chip.**

1. **Run CHKDSK now:**
   ```
   chkdsk C: /f /r /x
   ```
   Run in Command Prompt as Administrator. This will scan and attempt to fix bad sectors.

2.  **Update your drive firmware:**
   - Intel NVMe → use **Intel SSD Toolbox**
   - Samsung → use **Samsung Magician**
   - WD/SanDisk → use **WD Dashboard**
   - Generic → check your laptop OEM support page

3.  **Run manufacturer diagnostics:**
   - Most OEM tools have a "Full Diagnostic" scan — run it overnight.

4.  **Check Windows Event Viewer:**
   *Win + X → Event Viewer → Windows Logs → System* — look for Disk errors (Event ID 7, 11, 51).
""")
                st.warning("⚠️ If CHKDSK finds and fixes errors, back up immediately after — the drive may not survive another scan.")

        # ── POWER-RELATED ────────────────────────────────────────────────────
        elif mode == 3:
            with st.expander(" Fix: Power-related failure — stabilise power", expanded=True):
                st.markdown("""
**Unsafe shutdowns + CRC errors together point to unstable power delivery to the drive.**

1.  **Check your charger** — Use only the official charger. Third-party chargers can cause voltage fluctuations.
2.  **Check battery health** — Run `powercfg /batteryreport` in CMD. A degraded battery causes sudden power drops.
3.  **Enable Fast Startup** — *Settings → System → Power & Sleep → Additional power settings → Choose what the power button does → Turn on fast startup.*
4.  **For desktops — get a UPS** — Uninterruptible Power Supply prevents abrupt shutdowns during outages.
5.  **Update chipset & NVMe drivers** — Go to Device Manager → Disk Drives → right-click your NVMe → Update driver.
""")
                st.info(" **Tip:** Each unsafe shutdown risks partial writes — over time these corrupt the drive's internal mapping table, causing cascading failures.")

        # ── EARLY-LIFE DEFECT ────────────────────────────────────────────────
        elif mode == 5:
            with st.expander(" Fix: Early-life defect — contact vendor", expanded=True):
                st.markdown("""
**High error rates on a nearly new drive almost always mean a manufacturing defect.**

1.  **Document your evidence** — Note down: Drive model, serial number, hours on, error rates. Screenshot this app.
2.  **Contact your vendor / OEM:**
   - If bought separately → contact the NVMe brand (Samsung, WD, Crucial, etc.) for RMA.
   - If it came with a laptop → contact the laptop OEM (Lenovo, Dell, HP) support.
3.  **Request an RMA (Return Merchandise Authorisation)** — Most NVMe drives have a 3–5 year warranty. An early-life defect is almost always covered.
4.  **Run a burn-in test first to confirm:**
   Use **CrystalDiskMark** — run the full benchmark. If error rates spike during the test, that's your proof for the RMA claim.
5.  **Back up now** — Even if it looks stable, defective drives can fail without warning.
""")
                st.info("💡 **Tip:** Keep your purchase receipt and the drive's serial number — you'll need both for an RMA claim.")

SMARTCTL_PATH = r"C:\Program Files\smartmontools\bin\smartctl.exe"

# ── ALGORITHM ─────────────────────────────────────────────────────────────
def predict_failure_algorithm(temp, life, media, hours, rer, wer, unsafe, crc, tbw, tbr):
    all_reasons = []
    highest_mode = 0

    # Check ALL conditions — don't stop at first match
    if temp >= 70:
        all_reasons.append({
            'mode': 2,
            'label': 'Thermal failure',
            'reason': f"Temperature = {temp}°C >= 70°C critical threshold. Thermal stress degrading drive."
        })
        highest_mode = max(highest_mode, 2)

    if unsafe >= 8 and crc >= 3:
        all_reasons.append({
            'mode': 3,
            'label': 'Power-related failure',
            'reason': f"Unsafe shutdowns = {unsafe} (avg: 3) AND CRC errors = {crc} (avg: 0.5). Power instability detected."
        })
        highest_mode = max(highest_mode, 3)

    if life >= 80:
        all_reasons.append({
            'mode': 1,
            'label': 'Wear-out failure',
            'reason': f"Percent_Life_Used = {life}% >= 80%. Flash memory nearing end-of-life."
        })
        highest_mode = max(highest_mode, 1)

    if media >= 3:
        all_reasons.append({
            'mode': 4,
            'label': 'Firmware / Controller failure',
            'reason': f"Media_Errors = {media} >= 3. All firmware failures in dataset had Media_Errors between 3–5."
        })
        highest_mode = max(highest_mode, 4)

    if hours < 3000 and (rer > 10 or wer > 10):
        all_reasons.append({
            'mode': 5,
            'label': 'Early-life defect',
            'reason': f"Power_On_Hours = {hours} < 3000 but error rate = {max(rer, wer):.1f} > 10. Abnormal for a new drive."
        })
        highest_mode = max(highest_mode, 5)

    if not all_reasons:
        return 0, ["All metrics within normal range. Drive is healthy."], 0

    return highest_mode, all_reasons, len(all_reasons)


# ── REAL DRIVE READER ─────────────────────────────────────────────────────
def get_real_drive_data():
    if not os.path.exists(SMARTCTL_PATH):
        return None, "smartmontools not found. Please install it from https://www.smartmontools.org"

    drive_paths = ["/dev/sda", "/dev/sdb", "/dev/nvme0", "/dev/nvme1"]
    raw_output = None

    for path in drive_paths:
        try:
            result = subprocess.run(
                [SMARTCTL_PATH, "-j", "-a", path],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode in [0, 4]:
                raw_output = result.stdout
                break
        except Exception:
            continue

    if not raw_output:
        return None, "Could not read drive data. Try running Command Prompt as Administrator, then restart Streamlit."

    try:
        data = json.loads(raw_output)
    except Exception:
        return None, "Could not parse drive data output."

    metrics = {}
    metrics['drive_model']  = data.get('model_name', 'Unknown')
    metrics['drive_serial'] = data.get('serial_number', 'Unknown')
    metrics['firmware']     = data.get('firmware_version', 'Unknown')
    metrics['capacity_gb']  = round(data.get('user_capacity', {}).get('bytes', 0) / 1e9, 1)
    metrics['Temperature_C']    = data.get('temperature', {}).get('current', 0)
    metrics['Power_On_Hours']   = data.get('power_on_time', {}).get('hours', 0)
    metrics['Unsafe_Shutdowns'] = data.get('power_cycle_count', 0)

    nvme = data.get('nvme_smart_health_information_log', {})
    if nvme:
        metrics['Percent_Life_Used'] = nvme.get('percentage_used', 0)
        metrics['Media_Errors']      = nvme.get('media_errors', 0)
        metrics['CRC_Errors']        = nvme.get('num_err_log_entries', 0)
        data_written = nvme.get('data_units_written', 0)
        data_read    = nvme.get('data_units_read', 0)
        metrics['Total_TBW_TB']      = round(data_written * 512000 / 1e12, 2)
        metrics['Total_TBR_TB']      = round(data_read    * 512000 / 1e12, 2)
        unsafe = nvme.get('unsafe_shutdowns', 0)
        if unsafe:
            metrics['Unsafe_Shutdowns'] = unsafe
    else:
        metrics['Percent_Life_Used'] = 0
        metrics['Media_Errors']      = 0
        metrics['CRC_Errors']        = 0
        metrics['Total_TBW_TB']      = 0.0
        metrics['Total_TBR_TB']      = 0.0
        smart_attrs = data.get('ata_smart_attributes', {}).get('table', [])
        for attr in smart_attrs:
            name = attr.get('name', '')
            val  = attr.get('raw', {}).get('value', 0)
            if 'Reallocated' in name:
                metrics['Media_Errors'] = val
            if 'CRC' in name or 'UDMA' in name:
                metrics['CRC_Errors'] = val
            if 'Total_LBAs_Written' in name:
                metrics['Total_TBW_TB'] = round(val * 512 / 1e12, 2)
            if 'Total_LBAs_Read' in name:
                metrics['Total_TBR_TB'] = round(val * 512 / 1e12, 2)
            if 'Wear_Leveling' in name or 'Life' in name:
                metrics['Percent_Life_Used'] = 100 - attr.get('value', 100)

    metrics['Read_Error_Rate']  = 0.0
    metrics['Write_Error_Rate'] = 0.0
    error_log = data.get('ata_smart_error_log', {})
    if error_log:
        count = error_log.get('summary', {}).get('count', 0)
        metrics['Read_Error_Rate']  = round(count * 0.5, 2)
        metrics['Write_Error_Rate'] = round(count * 0.5, 2)

    return metrics, None


# ── SIDEBAR ───────────────────────────────────────────────────────────────
st.sidebar.title("Filters")
vendors = ['All'] + sorted(df['Vendor'].unique().tolist())
selected_vendor = st.sidebar.selectbox("Vendor", vendors)
selected_mode = st.sidebar.selectbox(
    "Failure mode",
    options=[0, 1, 4, 5],
    format_func=lambda x: "All drives" if x == 0 else MODE_LABELS[x]
)
st.sidebar.markdown("---")
st.sidebar.caption("NVMe Fleet Monitor · Lenovo Project")

filtered = df.copy()
if selected_vendor != 'All':
    filtered = filtered[filtered['Vendor'] == selected_vendor]
if selected_mode != 0:
    filtered = filtered[filtered['Failure_Mode'] == selected_mode]

# ── TITLE ─────────────────────────────────────────────────────────────────
st.title("🖥️ NVMe Drive Health Monitor")
st.caption("Lenovo Fleet Monitor — ML analysis + real-time system drive detection")
st.markdown("---")

# ── SECTION 1: YOUR SYSTEM DRIVE ─────────────────────────────────────────
st.subheader("🔍 Your system drive — live health check")
st.caption("Reads real SMART telemetry from your laptop's NVMe/SSD drive using smartmontools")

scan_col, _ = st.columns([1, 3])
scan_clicked = scan_col.button("Scan my drive now", type="primary")

if scan_clicked:
    with st.spinner("Reading drive SMART data from your system..."):
        drive_data, error_msg = get_real_drive_data()

    if error_msg:
        st.error(f"Could not read drive: {error_msg}")
        st.info("Tip: Right-click Command Prompt > Run as Administrator, then run: streamlit run app.py")
    else:
        st.markdown("##### Drive information")
        d1, d2, d3, d4 = st.columns(4)
        d1.metric("Model",    drive_data.get('drive_model', 'Unknown'))
        d2.metric("Firmware", drive_data.get('firmware', 'Unknown'))
        d3.metric("Capacity", f"{drive_data.get('capacity_gb', 0)} GB")
        d4.metric("Hours on", f"{drive_data.get('Power_On_Hours', 0):,} hrs")

        st.markdown("##### SMART metrics")
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Temperature",       f"{drive_data.get('Temperature_C', 0)} °C")
        m2.metric("Life used",         f"{drive_data.get('Percent_Life_Used', 0)} %")
        m3.metric("Media errors",      drive_data.get('Media_Errors', 0))
        m4.metric("CRC errors",        drive_data.get('CRC_Errors', 0))
        m5.metric("Unsafe shutdowns",  drive_data.get('Unsafe_Shutdowns', 0))

        pred, reasons, reason_count = predict_failure_algorithm(
            temp   = drive_data.get('Temperature_C', 0),
            life   = drive_data.get('Percent_Life_Used', 0),
            media  = drive_data.get('Media_Errors', 0),
            hours  = drive_data.get('Power_On_Hours', 0),
            rer    = drive_data.get('Read_Error_Rate', 0),
            wer    = drive_data.get('Write_Error_Rate', 0),
            unsafe = drive_data.get('Unsafe_Shutdowns', 0),
            crc    = drive_data.get('CRC_Errors', 0),
            tbw    = drive_data.get('Total_TBW_TB', 0),
            tbr    = drive_data.get('Total_TBR_TB', 0)
        )

        st.markdown("##### Prediction result for your drive")

        if pred == 0:
            st.success("✅  Healthy — Drive is operating normally.")
        elif pred in [1, 3]:
            st.warning(f"⚠️  {reason_count} issue(s) detected — action recommended.")
        else:
            st.error(f"🔴  {reason_count} issue(s) detected — immediate attention required!")

        for r in reasons:
            if pred == 0:
                st.info(f"**Result:** {r}")
            else:
                severity = "🔴" if r['mode'] in [2, 4, 5] else "⚠️"
                st.warning(f"{severity} **{r['label']}** — {r['reason']}")

        if pred != 0 and reason_count > 1:
            st.markdown("##### Failure contribution breakdown")
            render_failure_pie(reasons)

        if pred != 0:
            st.markdown("---")
            render_suggestions(reasons)

st.markdown("---")

# ── SECTION 2: FLEET ALERTS ───────────────────────────────────────────────
st.subheader("Fleet alerts")
wear_count = len(df[df['Failure_Mode'] == 1])
fw_count   = len(df[df['Failure_Mode'] == 4])
el_count   = len(df[df['Failure_Mode'] == 5])

if wear_count > 0:
    st.warning(f"⚠️  {wear_count} drives near end-of-life (Percent_Life_Used > 80%).")
if fw_count > 0:
    st.error(f"🔴  {fw_count} drives have firmware / controller errors.")
if el_count > 0:
    st.info(f"🔵  {el_count} drives failed early (< 3000 hours).")
st.markdown("---")

# ── SECTION 3: KPI CARDS ──────────────────────────────────────────────────
st.subheader("Fleet overview")
total    = len(filtered)
failing  = len(filtered[filtered['Failure_Flag'] == 1])
fail_pct = (failing / total * 100) if total > 0 else 0
avg_temp = filtered['Temperature_C'].mean()
avg_life = filtered['Percent_Life_Used'].mean()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total drives",    f"{total:,}")
k2.metric("Failing drives",  f"{failing}",
          delta=f"{fail_pct:.1f}% of fleet", delta_color="inverse")
k3.metric("Avg temperature", f"{avg_temp:.1f} °C")
k4.metric("Avg life used",   f"{avg_life:.1f} %")
st.markdown("---")

# ── SECTION 4: CHARTS ─────────────────────────────────────────────────────
st.subheader("Failure pattern analysis")
col_left, col_right = st.columns(2)

with col_left:
    mode_counts = (
        filtered['Failure_Mode']
        .map({0:'Healthy', 1:'Wear-out', 4:'Firmware', 5:'Early-life'})
        .value_counts().reset_index()
    )
    mode_counts.columns = ['Mode', 'Count']
    fig1 = px.bar(mode_counts, x='Mode', y='Count', color='Mode',
                  color_discrete_map={
                      'Healthy':'#1D9E75', 'Wear-out':'#BA7517',
                      'Firmware':'#E24B4A', 'Early-life':'#378ADD'
                  }, title="Drives by failure mode")
    fig1.update_layout(showlegend=False, height=350)
    st.plotly_chart(fig1, use_container_width=True)

with col_right:
    scatter_df = filtered.copy()
    scatter_df['Status'] = scatter_df['Failure_Mode'].map(
        {0:'Healthy', 1:'Wear-out', 4:'Firmware', 5:'Early-life'})
    fig2 = px.scatter(scatter_df, x='Power_On_Hours', y='Percent_Life_Used',
                      color='Status',
                      color_discrete_map={
                          'Healthy':'#1D9E75', 'Wear-out':'#BA7517',
                          'Firmware':'#E24B4A', 'Early-life':'#378ADD'
                      },
                      title="Life used vs hours powered on")
    fig2.update_layout(height=350)
    st.plotly_chart(fig2, use_container_width=True)

st.subheader("What causes failures — feature importance")
st.caption("From the Random Forest ML model trained on 10,000 drives")
importances = pd.DataFrame({
    'Feature':    FEATURE_COLS,
    'Importance': model.feature_importances_[:len(FEATURE_COLS)]
}).sort_values('Importance', ascending=True)
fig3 = px.bar(importances, x='Importance', y='Feature', orientation='h',
              color='Importance', color_continuous_scale='Reds',
              title="Top failure drivers")
fig3.update_layout(height=420, coloraxis_showscale=False)
st.plotly_chart(fig3, use_container_width=True)
st.markdown("---")

# ── SECTION 5: AT-RISK DRIVES TABLE ──────────────────────────────────────
st.subheader("At-risk drives in fleet")
at_risk = filtered[filtered['Failure_Flag'] == 1][[
    'Drive_ID', 'Vendor', 'Model', 'Firmware_Version',
    'Failure_Mode', 'Temperature_C',
    'Percent_Life_Used', 'Media_Errors', 'Power_On_Hours'
]].copy()
at_risk['Failure_Mode'] = at_risk['Failure_Mode'].map(MODE_LABELS)
at_risk.columns = [
    'Drive ID', 'Vendor', 'Model', 'Firmware',
    'Failure Mode', 'Temp (°C)', 'Life Used (%)', 'Media Errors', 'Hours On'
]
if len(at_risk) == 0:
    st.success("No at-risk drives match the current filters.")
else:
    st.dataframe(at_risk, use_container_width=True, hide_index=True)
st.markdown("---")

# ── SECTION 6: MANUAL PREDICTOR ──────────────────────────────────────────
st.subheader("Manual drive predictor")
st.caption("Enter any drive's values manually to get a prediction")

with st.expander("Open manual predictor"):
    c1, c2, c3 = st.columns(3)
    temp_m   = c1.number_input("Temperature (°C)",  20,   80,    40)
    life_m   = c2.number_input("Life used (%)",       0,   125,   20)
    media_m  = c3.number_input("Media errors",        0,    10,    0)
    hours_m  = c1.number_input("Power-on hours",      0, 60000, 5000)
    rer_m    = c2.number_input("Read error rate",    0.0,  35.0,  5.0)
    wer_m    = c3.number_input("Write error rate",   0.0,  35.0,  5.0)
    unsafe_m = c1.number_input("Unsafe shutdowns",   0,    15,    2)
    crc_m    = c2.number_input("CRC errors",          0,    10,    0)
    tbw_m    = c3.number_input("Total TBW (TB)",     0.0, 600.0, 50.0)
    tbr_m    = c1.number_input("Total TBR (TB)",     0.0, 720.0, 50.0)

    if st.button("Predict", type="primary"):
        pred_m, reasons_m, reason_count_m = predict_failure_algorithm(
            temp_m, life_m, media_m, hours_m,
            rer_m, wer_m, unsafe_m, crc_m, tbw_m, tbr_m
        )

        if pred_m == 0:
            st.success("✅  Healthy — Drive is operating normally.")
        elif pred_m in [1, 3]:
            st.warning(f"⚠️  {reason_count_m} issue(s) detected — action recommended.")
        else:
            st.error(f"🔴  {reason_count_m} issue(s) detected — immediate attention required!")

        for r in reasons_m:
            if pred_m == 0:
                st.info(f"**Result:** {r}")
            else:
                severity = "🔴" if r['mode'] in [2, 4, 5] else "⚠️"
                st.warning(f"{severity} **{r['label']}** — {r['reason']}")

        if pred_m != 0 and reason_count_m > 1:
            st.markdown("##### Failure contribution breakdown")
            render_failure_pie(reasons_m)

        if pred_m != 0:
            st.markdown("---")
            render_suggestions(reasons_m)