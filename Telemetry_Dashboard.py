import fastf1
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import numpy as np

# Enable FastF1 cache for session data (not schedules)
fastf1.Cache.enable_cache("./cache")

st.title("F1 Driver Telemetry Dashboard")

# -----------------------------
# SIDEBAR CONTROLS
# -----------------------------
st.sidebar.title("Session Selection")
year = st.sidebar.selectbox("Year", [2023, 2022, 2021])

# Get events fresh and remove "Testing"
schedule = fastf1.get_event_schedule(year, include_testing=False)  # ⬅ This excludes testing
schedule = schedule.reset_index(drop=True)

# Use GP names from filtered schedule only
gp_name = st.sidebar.selectbox("Grand Prix", schedule["EventName"].tolist())
session_type = st.sidebar.selectbox("Session", ["Q", "R", "FP1", "FP2", "FP3"])

# Find round number from filtered schedule
gp_round = int(schedule.loc[schedule["EventName"] == gp_name, "RoundNumber"].iloc[0])

# -----------------------------
# LOAD SESSION SAFELY
# -----------------------------
try:
    session = fastf1.get_session(year, gp_round, session_type)
    session.load()
except Exception as e:
    st.error(f"Failed to load session data: {e}")
    st.stop()

if session.laps.empty:
    st.error("No lap data available for this session.")
    st.stop()

# -----------------------------
# DRIVER SELECTION
# -----------------------------
drivers = session.laps['Driver'].unique().tolist()
driver1 = st.sidebar.selectbox("Primary Driver", drivers, index=0)
driver2 = st.sidebar.selectbox("Compare With (Optional)", ["None"] + drivers)

# -----------------------------
# FUNCTION TO LOAD FASTEST LAP
# -----------------------------
def get_fastest_lap_data(session, driver):
    try:
        lap = session.laps.pick_fastest(driver)
        if lap is None or lap.empty:
            return None, None, None
        data = lap.get_car_data().add_distance()
        pos = lap.get_pos_data()
        return lap, data, pos
    except Exception:
        return None, None, None

lap1, data1, pos1 = get_fastest_lap_data(session, driver1)
if lap1 is None:
    st.error(f"No fastest lap data available for driver {driver1}.")
    st.stop()

if driver2 != "None":
    lap2, data2, pos2 = get_fastest_lap_data(session, driver2)
    if lap2 is None:
        st.warning(f"No fastest lap data available for driver {driver2}. Comparison disabled.")
        data2 = None
        pos2 = None
else:
    data2 = None
    pos2 = None

# -----------------------------
# TRACK MAP
# -----------------------------
st.header("Track Map")
track_map = go.Figure()
track_map.add_trace(go.Scatter(x=pos1['X'], y=pos1['Y'], mode='lines', name=driver1, line=dict(color='red')))
if pos2 is not None:
    track_map.add_trace(go.Scatter(x=pos2['X'], y=pos2['Y'], mode='lines', name=driver2, line=dict(color='orange')))
track_map.update_layout(title="Racing Line", xaxis_title="X", yaxis_title="Y", legend_title="Driver", height=500)
st.plotly_chart(track_map, use_container_width=True)

# -----------------------------
# TELEMETRY PLOTS
# -----------------------------
st.header("Telemetry Plots")
fig, ax = plt.subplots(4, 1, figsize=(12, 12), sharex=True)

ax[0].plot(data1['Distance'], data1['Speed'], label=driver1, color='red')
if data2 is not None:
    ax[0].plot(data2['Distance'], data2['Speed'], label=driver2, color='orange')
ax[0].set_ylabel('Speed (km/h)')
ax[0].legend()
ax[0].grid(True)

ax[1].plot(data1['Distance'], data1['Throttle'], label=driver1, color='green')
if data2 is not None:
    ax[1].plot(data2['Distance'], data2['Throttle'], label=driver2, color='lime')
ax[1].set_ylabel('Throttle (%)')
ax[1].grid(True)

ax[2].plot(data1['Distance'], data1['Brake'], label=driver1, color='blue')
if data2 is not None:
    ax[2].plot(data2['Distance'], data2['Brake'], label=driver2, color='cyan')
ax[2].set_ylabel('Brake')
ax[2].grid(True)

ax[3].plot(data1['Distance'], data1['nGear'], label=driver1, color='purple')
if data2 is not None:
    ax[3].plot(data2['Distance'], data2['nGear'], label=driver2, color='violet')
ax[3].set_ylabel('Gear')
ax[3].set_xlabel('Distance (m)')
ax[3].grid(True)

fig.tight_layout()
st.pyplot(fig)

# -----------------------------
# RADAR CHART
# -----------------------------
st.header("Driver Style Comparison (Radar Chart)")

def extract_driver_profile(df):
    return {
        'Avg Speed': np.mean(df['Speed']),
        'Max Throttle': np.max(df['Throttle']),
        'Avg Throttle': np.mean(df['Throttle']),
        'Brake Events': np.sum(df['Brake']),
        'Avg Gear': np.mean(df['nGear'])
    }

profile1 = extract_driver_profile(data1)
labels = list(profile1.keys())
values1 = list(profile1.values())

radar_fig = go.Figure()
radar_fig.add_trace(go.Scatterpolar(r=values1, theta=labels, fill='toself', name=driver1, line_color='red'))

if data2 is not None:
    profile2 = extract_driver_profile(data2)
    values2 = list(profile2.values())
    radar_fig.add_trace(go.Scatterpolar(r=values2, theta=labels, fill='toself', name=driver2, line_color='orange'))

radar_fig.update_layout(polar=dict(radialaxis=dict(visible=True)), showlegend=True, height=600)
st.plotly_chart(radar_fig, use_container_width=True)

# -----------------------------
# RAW DATA TOGGLE
# -----------------------------
if st.checkbox("Show Raw Telemetry Data"):
    st.write(f"{driver1} Telemetry")
    st.dataframe(data1.reset_index(drop=True))
    if data2 is not None:
        st.write(f"{driver2} Telemetry")
        st.dataframe(data2.reset_index(drop=True))
