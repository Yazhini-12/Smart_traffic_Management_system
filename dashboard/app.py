import streamlit as st
import pandas as pd
import os
import time

# ============================================================
# INTELLI-TRAFFIC DASHBOARD
# ============================================================

st.set_page_config(
    page_title="INTELLI-TRAFFIC",
    page_icon="🚦",
    layout="wide"
)

# ============================================================
# PATH
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

RESULTS_FILE = os.path.join(
    BASE_DIR,
    "results.csv"
)

# ============================================================
# CUSTOM CSS
# ============================================================

st.markdown(
    """
    <style>

    .main {
        background-color: #0f172a;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }

    .title {
        font-size: 42px;
        font-weight: 800;
        text-align: center;
        margin-bottom: 0;
    }

    .subtitle {
        text-align: center;
        font-size: 18px;
        color: #94a3b8;
        margin-bottom: 30px;
    }

    .metric-card {
        background: #1e293b;
        border-radius: 15px;
        padding: 20px;
        text-align: center;
        border: 1px solid #334155;
        min-height: 130px;
    }

    .direction-title {
        font-size: 20px;
        font-weight: 700;
    }

    .big-number {
        font-size: 32px;
        font-weight: 800;
    }

    .small-text {
        color: #94a3b8;
        font-size: 14px;
    }

    .green-box {
        background: #064e3b;
        border: 1px solid #10b981;
        border-radius: 15px;
        padding: 22px;
        text-align: center;
    }

    .red-box {
        background: #450a0a;
        border: 1px solid #ef4444;
        border-radius: 15px;
        padding: 22px;
        text-align: center;
    }

    .yellow-box {
        background: #422006;
        border: 1px solid #f59e0b;
        border-radius: 15px;
        padding: 22px;
        text-align: center;
    }

    .normal-box {
        background: #172554;
        border: 1px solid #3b82f6;
        border-radius: 15px;
        padding: 22px;
        text-align: center;
    }

    </style>
    """,
    unsafe_allow_html=True
)

# ============================================================
# HEADER
# ============================================================

st.markdown(
    '<div class="title">🚦 INTELLI-TRAFFIC</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'AI-Based Adaptive, Predictive & Emergency-Aware '
    'Smart Traffic Management System'
    '</div>',
    unsafe_allow_html=True
)

# ============================================================
# LOAD DATA
# ============================================================

if not os.path.exists(RESULTS_FILE):

    st.warning(
        "Waiting for SUMO controller to generate results.csv..."
    )

    st.info(
        "Start controller.py first. "
        "The dashboard will display data once results.csv is created."
    )

    st.stop()


try:

    df = pd.read_csv(
        RESULTS_FILE
    )

except Exception as e:

    st.error(
        f"Could not read results.csv: {e}"
    )

    st.stop()


# ============================================================
# EMPTY DATA CHECK
# ============================================================

if df.empty:

    st.warning(
        "results.csv exists, but no traffic data has been recorded yet."
    )

    st.stop()


# ============================================================
# NORMALIZE COLUMN NAMES
# ============================================================

df.columns = [
    str(column).strip()
    for column in df.columns
]


# ============================================================
# LAST RECORD
# ============================================================

latest = df.iloc[-1]


def get_value(
    column,
    default=0
):

    if column not in df.columns:

        return default

    value = latest[column]

    if pd.isna(value):

        return default

    return value


# ============================================================
# CURRENT STATE
# ============================================================

current_green = str(
    get_value(
        "current_green",
        "UNKNOWN"
    )
)

selected_direction = str(
    get_value(
        "selected",
        "UNKNOWN"
    )
)

mode = str(
    get_value(
        "mode",
        "NORMAL"
    )
)

simulation_time = float(
    get_value(
        "time",
        0
    )
)


# ============================================================
# TOP STATUS
# ============================================================

col1, col2, col3, col4 = st.columns(4)


with col1:

    st.metric(
        "Simulation Time",
        f"{simulation_time:.0f} s"
    )


with col2:

    st.metric(
        "Current Green",
        current_green
    )


with col3:

    st.metric(
        "AI Decision",
        selected_direction
    )


with col4:

    st.metric(
        "Control Mode",
        mode
    )


st.divider()


# ============================================================
# DIRECTION DATA
# ============================================================

directions = [
    "NORTH",
    "SOUTH",
    "EAST",
    "WEST"
]


vehicle_columns = {
    "NORTH": "north_vehicles",
    "SOUTH": "south_vehicles",
    "EAST": "east_vehicles",
    "WEST": "west_vehicles"
}


queue_columns = {
    "NORTH": "north_queue",
    "SOUTH": "south_queue",
    "EAST": "east_queue",
    "WEST": "west_queue"
}


waiting_columns = {
    "NORTH": "north_waiting",
    "SOUTH": "south_waiting",
    "EAST": "east_waiting",
    "WEST": "west_waiting"
}


speed_columns = {
    "NORTH": "north_speed",
    "SOUTH": "south_speed",
    "EAST": "east_speed",
    "WEST": "west_speed"
}


priority_columns = {
    "NORTH": "north_priority",
    "SOUTH": "south_priority",
    "EAST": "east_priority",
    "WEST": "west_priority"
}


ambulance_columns = {
    "NORTH": "north_ambulance",
    "SOUTH": "south_ambulance",
    "EAST": "east_ambulance",
    "WEST": "west_ambulance"
}


# ============================================================
# TRAFFIC OVERVIEW
# ============================================================

st.subheader(
    "🚗 Live Traffic State"
)


cols = st.columns(4)


for index, direction in enumerate(directions):

    vehicles = get_value(
        vehicle_columns[direction],
        0
    )

    queue = get_value(
        queue_columns[direction],
        0
    )

    waiting = get_value(
        waiting_columns[direction],
        0
    )

    speed = get_value(
        speed_columns[direction],
        0
    )

    priority = get_value(
        priority_columns[direction],
        0
    )

    ambulance = get_value(
        ambulance_columns[direction],
        0
    )


    with cols[index]:

        if direction == current_green:

            box_class = "green-box"

        elif direction == selected_direction:

            box_class = "yellow-box"

        else:

            box_class = "normal-box"


        st.markdown(
            f"""
            <div class="{box_class}">

                <div class="direction-title">
                    {direction}
                </div>

                <br>

                <div class="big-number">
                    🚗 {int(vehicles)}
                </div>

                <div class="small-text">
                    Vehicles
                </div>

                <br>

                <div>
                    Queue: <b>{int(queue)}</b>
                </div>

                <div>
                    Waiting: <b>{float(waiting):.1f}s</b>
                </div>

                <div>
                    Speed: <b>{float(speed):.2f}</b>
                </div>

                <div>
                    Priority: <b>{float(priority):.1f}</b>
                </div>

                <div>
                    🚑 Ambulance: <b>{int(ambulance)}</b>
                </div>

            </div>
            """,
            unsafe_allow_html=True
        )


# ============================================================
# SIGNAL STATUS
# ============================================================

st.divider()

st.subheader(
    "🚦 Signal Status"
)


signal_cols = st.columns(4)


for index, direction in enumerate(directions):

    with signal_cols[index]:

        if direction == current_green:

            st.success(
                f"🟢 {direction}\n\nGREEN"
            )

        else:

            st.error(
                f"🔴 {direction}\n\nRED"
            )


# ============================================================
# EMERGENCY STATUS
# ============================================================

st.divider()

st.subheader(
    "🚑 Emergency Detection"
)


ambulance_total = int(
    get_value(
        "total_ambulances",
        0
    )
)


if ambulance_total > 0:

    emergency_direction = None

    for direction in directions:

        ambulance_count = int(
            get_value(
                ambulance_columns[direction],
                0
            )
        )

        if ambulance_count > 0:

            emergency_direction = direction
            break


    st.markdown(
        f"""
        <div class="red-box">

            <h2>🚨 EMERGENCY VEHICLE DETECTED</h2>

            <h3>
                Ambulances: {ambulance_total}
            </h3>

            <h3>
                Priority Direction: {emergency_direction}
            </h3>

            <p>
                Emergency-aware signal control is active.
            </p>

        </div>
        """,
        unsafe_allow_html=True
    )

else:

    st.markdown(
        """
        <div class="green-box">

            <h2>🚑 NO ACTIVE EMERGENCY</h2>

            <p>
                Normal adaptive traffic management is active.
            </p>

        </div>
        """,
        unsafe_allow_html=True
    )


# ============================================================
# AI DECISION
# ============================================================

st.divider()

st.subheader(
    "🧠 Intelligent Decision Engine"
)


decision_col1, decision_col2 = st.columns(2)


with decision_col1:

    st.metric(
        "Selected Direction",
        selected_direction
    )


with decision_col2:

    st.metric(
        "Operating Mode",
        mode
    )


# ============================================================
# PRIORITY CHART
# ============================================================

st.subheader(
    "📊 Direction Priority"
)


priority_data = pd.DataFrame(
    {
        "Direction": directions,
        "Priority": [
            float(
                get_value(
                    priority_columns[d],
                    0
                )
            )
            for d in directions
        ]
    }
)


st.bar_chart(
    priority_data.set_index(
        "Direction"
    )
)


# ============================================================
# VEHICLE COUNT CHART
# ============================================================

st.subheader(
    "🚗 Current Vehicle Distribution"
)


vehicle_data = pd.DataFrame(
    {
        "Direction": directions,
        "Vehicles": [
            int(
                get_value(
                    vehicle_columns[d],
                    0
                )
            )
            for d in directions
        ]
    }
)


st.bar_chart(
    vehicle_data.set_index(
        "Direction"
    )
)


# ============================================================
# WAITING TIME CHART
# ============================================================

st.subheader(
    "⏱ Waiting Time"
)


waiting_data = pd.DataFrame(
    {
        "Direction": directions,
        "Waiting Time": [
            float(
                get_value(
                    waiting_columns[d],
                    0
                )
            )
            for d in directions
        ]
    }
)


st.bar_chart(
    waiting_data.set_index(
        "Direction"
    )
)


# ============================================================
# HISTORICAL TRAFFIC
# ============================================================

st.divider()

st.subheader(
    "📈 Traffic History"
)


if "time" in df.columns:

    history = df.copy()

    history = history.tail(100)


    history_columns = [
        "time",
        "north_vehicles",
        "south_vehicles",
        "east_vehicles",
        "west_vehicles"
    ]


    available_columns = [
        column
        for column in history_columns
        if column in history.columns
    ]


    if len(available_columns) > 1:

        chart = history[
            available_columns
        ].copy()


        chart = chart.set_index(
            "time"
        )


        st.line_chart(
            chart
        )


# ============================================================
# CONTROLLER LOG
# ============================================================

st.divider()

st.subheader(
    "📋 Recent Controller Decisions"
)


display_columns = [
    column
    for column in [
        "time",
        "current_green",
        "selected",
        "mode",
        "total_ambulances"
    ]
    if column in df.columns
]


if display_columns:

    st.dataframe(
        df[
            display_columns
        ].tail(10).iloc[::-1],
        use_container_width=True
    )


# ============================================================
# AUTO REFRESH
# ============================================================

st.divider()

st.caption(
    "Dashboard reads live data from SUMO controller → results.csv"
)


if st.button(
    "🔄 Refresh Dashboard"
):

    st.rerun()