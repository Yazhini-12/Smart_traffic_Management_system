import os
import csv
import sys
from collections import deque

try:
    import traci
except ImportError:
    sumo_home = os.environ.get("SUMO_HOME")

    if not sumo_home:
        raise

    sys.path.append(
        os.path.join(sumo_home, "tools")
    )

    import traci


# ============================================================
# INTELLI-TRAFFIC
# ADAPTIVE + PREDICTIVE + EMERGENCY + FAIRNESS
# ============================================================

PROJECT_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

SUMO_CONFIG = os.path.join(
    PROJECT_DIR,
    "sumo",
    "simulation.sumocfg"
)

RESULTS_FILE = os.path.join(
    PROJECT_DIR,
    "results.csv"
)

SUMO_BINARY = "sumo-gui"

TLS_ID = "J1"

SIMULATION_END = 1000


# ============================================================
# CONTROLLER SETTINGS
# ============================================================

DECISION_INTERVAL = 3.0

MIN_GREEN = 12.0

MAX_GREEN = 35.0

EMERGENCY_MAX_GREEN = 55.0

YELLOW_TIME = 3.0

SIGNIFICANT_PRIORITY_FACTOR = 1.20

HISTORY_SIZE = 6


DIRECTIONS = (
    "NORTH",
    "SOUTH",
    "EAST",
    "WEST"
)


# ============================================================
# GLOBAL VARIABLES
# ============================================================

current_green = None

green_started_at = 0.0

last_served = {
    "NORTH": 0.0,
    "SOUTH": 0.0,
    "EAST": 0.0,
    "WEST": 0.0
}


history = {

    direction: deque(
        maxlen=HISTORY_SIZE
    )

    for direction in DIRECTIONS
}


controlled_links = []

incoming_lanes = {

    "NORTH": [],
    "SOUTH": [],
    "EAST": [],
    "WEST": []

}


csv_file = None

writer = None


# ============================================================
# DIRECTION DETECTION
# ============================================================

def get_direction_from_lane(
    lane_id
):

    if not lane_id:
        return None

    lane = str(
        lane_id
    )

    lane_upper = lane.upper()

    # --------------------------------------------------------
    # YOUR SUMO NETWORK STYLE
    # --------------------------------------------------------

    if lane_upper.startswith(
        "N_IN"
    ):
        return "NORTH"

    if lane_upper.startswith(
        "S_IN"
    ):
        return "SOUTH"

    if lane_upper.startswith(
        "E_IN"
    ):
        return "EAST"

    if lane_upper.startswith(
        "W_IN"
    ):
        return "WEST"

    # --------------------------------------------------------
    # FALLBACK
    # --------------------------------------------------------

    first_part = (
        lane_upper
        .replace("-", "_")
        .split("_")[0]
    )

    mapping = {

        "N": "NORTH",
        "NORTH": "NORTH",

        "S": "SOUTH",
        "SOUTH": "SOUTH",

        "E": "EAST",
        "EAST": "EAST",

        "W": "WEST",
        "WEST": "WEST"

    }

    return mapping.get(
        first_part
    )


# ============================================================
# BUILD TRAFFIC LIGHT MAP
# ============================================================

def build_tls_map():

    global controlled_links
    global incoming_lanes

    controlled_links = (
        traci.trafficlight
        .getControlledLinks(
            TLS_ID
        )
    )

    incoming_lanes = {

        "NORTH": [],
        "SOUTH": [],
        "EAST": [],
        "WEST": []

    }

    for links in controlled_links:

        if not links:
            continue

        for link in links:

            if not link:
                continue

            incoming_lane = link[0]

            direction = (
                get_direction_from_lane(
                    incoming_lane
                )
            )

            if direction is None:
                continue

            if (
                incoming_lane
                not in
                incoming_lanes[
                    direction
                ]
            ):

                incoming_lanes[
                    direction
                ].append(
                    incoming_lane
                )


    print()
    print("=" * 90)

    print(
        "TRAFFIC LIGHT LINK MAP"
    )

    print("=" * 90)

    for direction in DIRECTIONS:

        print(
            f"{direction}:"
        )

        for lane in incoming_lanes[
            direction
        ]:

            print(
                f"   {lane}"
            )

    print("=" * 90)


    missing = [

        direction

        for direction in DIRECTIONS

        if not incoming_lanes[
            direction
        ]

    ]

    if missing:

        raise RuntimeError(

            "Could not detect incoming lanes for: "

            + ", ".join(
                missing
            )

        )


# ============================================================
# CREATE SIGNAL STATE
# ============================================================

def create_signal_state(
    green_direction=None,
    yellow_direction=None
):

    state = [

        "r"

        for _ in controlled_links

    ]


    for index, links in enumerate(
        controlled_links
    ):

        if not links:
            continue


        for link in links:

            if not link:
                continue


            incoming_lane = link[0]


            direction = (
                get_direction_from_lane(
                    incoming_lane
                )
            )


            if direction is None:
                continue


            # =================================================
            # GREEN HAS PRIORITY
            # =================================================

            if (
                green_direction is not None
                and
                direction == green_direction
            ):

                state[index] = "G"

                break


            # =================================================
            # YELLOW
            # =================================================

            if (
                yellow_direction is not None
                and
                direction == yellow_direction
            ):

                state[index] = "y"

                break


    return "".join(
        state
    )


# ============================================================
# SET GREEN
# ============================================================

def set_green(
    direction
):

    state = create_signal_state(

        green_direction=direction

    )

    traci.trafficlight.setRedYellowGreenState(

        TLS_ID,

        state

    )


# ============================================================
# PREPARE NEXT DIRECTION
# ============================================================

def set_prepare(
    current_direction,
    next_direction
):

    """
    IMPORTANT:

    Current direction remains GREEN.

    Next direction becomes YELLOW.

    All other directions remain RED.

    Example:

    NORTH = GREEN
    SOUTH = RED
    EAST  = YELLOW
    WEST  = RED
    """

    state = create_signal_state(

        green_direction=current_direction,

        yellow_direction=next_direction

    )

    traci.trafficlight.setRedYellowGreenState(

        TLS_ID,

        state

    )

    return state


# ============================================================
# SIGNAL DISPLAY
# ============================================================

def print_signal_state(
    current_direction=None,
    yellow_direction=None
):

    print()
    print(
        "SIGNAL STATE"
    )

    print("-" * 55)


    for direction in DIRECTIONS:

        if (
            direction
            ==
            current_direction
        ):

            print(
                f"🟢 {direction} = GREEN"
            )

        elif (
            direction
            ==
            yellow_direction
        ):

            print(
                f"🟡 {direction} = YELLOW"
            )

        else:

            print(
                f"🔴 {direction} = RED"
            )

    print("-" * 55)


# ============================================================
# AMBULANCE DETECTION
# ============================================================

def is_ambulance(
    vehicle_id
):

    try:

        vehicle_type = (
            traci.vehicle
            .getTypeID(
                vehicle_id
            )
            .lower()
        )

    except Exception:

        vehicle_type = ""


    vehicle_name = (
        str(
            vehicle_id
        )
        .lower()
    )


    return (

        vehicle_type
        ==
        "ambulance"

        or

        "ambulance"
        in
        vehicle_type

        or

        "ambulance"
        in
        vehicle_name

        or

        vehicle_name.startswith(
            "amb_"
        )

    )


# ============================================================
# AMBULANCE ETA
# ============================================================

def ambulance_eta(
    vehicle_id
):

    try:

        lane_id = (
            traci.vehicle
            .getLaneID(
                vehicle_id
            )
        )


        if (
            not lane_id
            or
            lane_id.startswith(":")
        ):

            return 9999.0


        position = (
            traci.vehicle
            .getLanePosition(
                vehicle_id
            )
        )


        lane_length = (
            traci.lane
            .getLength(
                lane_id
            )
        )


        distance = max(

            0.0,

            lane_length
            -
            position

        )


        speed = max(

            0.1,

            traci.vehicle
            .getSpeed(
                vehicle_id
            )

        )


        return (
            distance
            /
            speed
        )


    except Exception:

        return 9999.0


# ============================================================
# TRAFFIC COLLECTION
# ============================================================

def collect_traffic():

    traffic = {}


    for direction in DIRECTIONS:

        vehicle_ids = set()

        ambulances = []

        total_waiting = 0.0

        total_speed = 0.0

        speed_count = 0

        queue = 0

        occupancy_sum = 0.0

        lane_count = 0


        for lane_id in incoming_lanes[
            direction
        ]:

            try:

                ids = (
                    traci.lane
                    .getLastStepVehicleIDs(
                        lane_id
                    )
                )


                vehicle_ids.update(
                    ids
                )


                queue += (
                    traci.lane
                    .getLastStepHaltingNumber(
                        lane_id
                    )
                )


                total_waiting += (
                    traci.lane
                    .getWaitingTime(
                        lane_id
                    )
                )


                vehicle_count = (
                    traci.lane
                    .getLastStepVehicleNumber(
                        lane_id
                    )
                )


                mean_speed = (
                    traci.lane
                    .getLastStepMeanSpeed(
                        lane_id
                    )
                )


                if vehicle_count > 0:

                    total_speed += (

                        mean_speed
                        *
                        vehicle_count

                    )

                    speed_count += (
                        vehicle_count
                    )


                occupancy_sum += (
                    traci.lane
                    .getLastStepOccupancy(
                        lane_id
                    )
                )


                lane_count += 1


            except Exception:

                continue


        for vehicle_id in vehicle_ids:

            if is_ambulance(
                vehicle_id
            ):

                ambulances.append(
                    vehicle_id
                )


        if speed_count > 0:

            mean_speed = (

                total_speed
                /
                speed_count

            )

        else:

            mean_speed = 0.0


        if lane_count > 0:

            occupancy = (

                occupancy_sum
                /
                lane_count

            )

        else:

            occupancy = 0.0


        traffic[
            direction
        ] = {

            "vehicles":
                len(
                    vehicle_ids
                ),

            "queue":
                int(
                    queue
                ),

            "waiting":
                float(
                    total_waiting
                ),

            "speed":
                float(
                    mean_speed
                ),

            "occupancy":
                float(
                    occupancy
                ),

            "ambulances":
                ambulances,

            "ambulance_eta":
                (
                    min(
                        ambulance_eta(
                            v
                        )
                        for v
                        in ambulances
                    )

                    if ambulances

                    else None
                )

        }


    return traffic


# ============================================================
# PREDICTIVE TRAFFIC HISTORY
# ============================================================

def update_history(
    traffic
):

    for direction in DIRECTIONS:

        data = traffic[
            direction
        ]

        history[
            direction
        ].append({

            "vehicles":
                data[
                    "vehicles"
                ],

            "queue":
                data[
                    "queue"
                ],

            "waiting":
                data[
                    "waiting"
                ]

        })


# ============================================================
# CONGESTION TREND
# ============================================================

def congestion_trend(
    direction
):

    values = history[
        direction
    ]


    if len(values) < 2:

        return 0.0


    first = values[0]

    latest = values[-1]


    vehicle_change = (

        latest[
            "vehicles"
        ]

        -

        first[
            "vehicles"
        ]

    )


    queue_change = (

        latest[
            "queue"
        ]

        -

        first[
            "queue"
        ]

    )


    waiting_change = (

        latest[
            "waiting"
        ]

        -

        first[
            "waiting"
        ]

    )


    return (

        vehicle_change
        +

        queue_change * 2.0

        +

        max(
            -20.0,
            min(
                20.0,
                waiting_change / 5.0
            )
        )

    )


# ============================================================
# STARVATION
# ============================================================

def get_starvation(
    direction,
    now
):

    return max(

        0.0,

        now
        -
        last_served[
            direction
        ]

    )


# ============================================================
# PRIORITY ENGINE
# ============================================================

def calculate_priorities(
    traffic,
    now
):

    priorities = {}


    for direction in DIRECTIONS:

        data = traffic[
            direction
        ]


        vehicles = data[
            "vehicles"
        ]

        queue = data[
            "queue"
        ]

        waiting = data[
            "waiting"
        ]

        speed = data[
            "speed"
        ]


        starvation = (
            get_starvation(
                direction,
                now
            )
        )


        trend = (
            congestion_trend(
                direction
            )
        )


        # ====================================================
        # NORMAL TRAFFIC SCORE
        # ====================================================

        traffic_score = (

            vehicles * 1.5

            +

            queue * 4.0

            +

            waiting * 0.8

        )


        # ====================================================
        # LOW SPEED BONUS
        # ====================================================

        if vehicles > 0:

            slow_bonus = max(

                0.0,

                10.0
                -
                speed

            )

            traffic_score += (

                slow_bonus
                *
                1.5

            )


        # ====================================================
        # PREDICTION
        # ====================================================

        prediction_score = max(

            -10.0,

            min(
                30.0,
                trend
            )

        )


        # ====================================================
        # FAIRNESS
        # ====================================================

        fairness_score = min(

            35.0,

            starvation
            *
            0.7

        )


        priorities[
            direction
        ] = (

            traffic_score

            +

            prediction_score

            +

            fairness_score

        )


    return priorities


# ============================================================
# NORMAL DIRECTION SELECTION
# ============================================================

def select_normal_direction(
    traffic,
    priorities,
    current_direction
):

    active = []


    for direction in DIRECTIONS:

        data = traffic[
            direction
        ]


        activity = (

            data[
                "vehicles"
            ]

            +

            data[
                "queue"
            ]

            +

            len(
                data[
                    "ambulances"
                ]
            )

        )


        if activity > 0:

            active.append(
                direction
            )


    if not active:

        return current_direction


    return max(

        active,

        key=lambda d: (

            priorities[
                d
            ],

            traffic[
                d
            ][
                "queue"
            ],

            traffic[
                d
            ][
                "vehicles"
            ],

            get_starvation(
                d,
                traci.simulation.getTime()
            )

        )

    )


# ============================================================
# EMERGENCY DIRECTION
# ============================================================

def select_emergency_direction(
    traffic
):

    emergencies = []


    for direction in DIRECTIONS:

        for vehicle_id in (
            traffic[
                direction
            ][
                "ambulances"
            ]
        ):

            emergencies.append(

                (

                    ambulance_eta(
                        vehicle_id
                    ),

                    direction,

                    vehicle_id

                )

            )


    if not emergencies:

        return None


    emergencies.sort(
        key=lambda x: x[0]
    )


    return emergencies[0][1]


# ============================================================
# SWITCH DIRECTION
# ============================================================

def switch_direction(
    old_direction,
    new_direction,
    emergency=False
):

    global current_green
    global green_started_at


    if (
        old_direction
        ==
        new_direction
    ):

        return


    print()
    print("=" * 100)


    if emergency:

        print(
            "🚨 EMERGENCY TRANSITION"
        )

    else:

        print(
            "🧠 NORMAL ADAPTIVE TRANSITION"
        )


    print(
        f"CURRENT : {old_direction}"
    )

    print(
        f"NEXT    : {new_direction}"
    )


    # ========================================================
    # STEP 1
    # ========================================================

    print()
    print(
        "STEP 1 - PREPARE"
    )


    print_signal_state(

        current_direction=
            old_direction,

        yellow_direction=
            new_direction

    )


    # ========================================================
    # VERY IMPORTANT
    #
    # CURRENT GREEN REMAINS GREEN
    # NEXT DIRECTION BECOMES YELLOW
    #
    # NO ALL RED HERE
    # ========================================================

    set_prepare(

        old_direction,

        new_direction

    )


    yellow_start = (
        traci.simulation.getTime()
    )


    while (

        traci.simulation.getTime()
        -
        yellow_start

        <

        YELLOW_TIME

    ):

        traci.simulationStep()


    # ========================================================
    # STEP 2
    # ========================================================

    print()
    print(
        "STEP 2 - SWITCH"
    )


    print_signal_state(

        current_direction=
            new_direction,

        yellow_direction=
            None

    )


    # ========================================================
    # OLD = RED
    # NEW = GREEN
    # EVERYTHING ELSE = RED
    # ========================================================

    set_green(
        new_direction
    )


    current_green = (
        new_direction
    )


    green_started_at = (
        traci.simulation.getTime()
    )


    last_served[
        new_direction
    ] = (
        green_started_at
    )


    print(
        f"🟢 {new_direction} is now GREEN"
    )

    print(
        f"🔴 {old_direction} is now RED"
    )

    print(
        "🔴 All other directions = RED"
    )

    print("=" * 100)


# ============================================================
# CSV HEADER
# ============================================================

CSV_HEADER = [

    "time",

    "north_vehicles",
    "south_vehicles",
    "east_vehicles",
    "west_vehicles",

    "north_queue",
    "south_queue",
    "east_queue",
    "west_queue",

    "north_wait",
    "south_wait",
    "east_wait",
    "west_wait",

    "north_speed",
    "south_speed",
    "east_speed",
    "west_speed",

    "north_priority",
    "south_priority",
    "east_priority",
    "west_priority",

    "north_ambulance",
    "south_ambulance",
    "east_ambulance",
    "west_ambulance",

    "total_ambulances",

    "current_green",

    "selected_direction",

    "mode"

]


# ============================================================
# OPEN CSV
# ============================================================

def open_results():

    global csv_file
    global writer


    csv_file = open(

        RESULTS_FILE,

        "w",

        newline="",

        encoding="utf-8"

    )


    writer = csv.writer(
        csv_file
    )


    writer.writerow(
        CSV_HEADER
    )


    csv_file.flush()


# ============================================================
# WRITE CSV
# ============================================================

def write_results(
    traffic,
    priorities,
    selected,
    mode
):

    now = (
        traci.simulation.getTime()
    )


    writer.writerow([

        now,

        traffic[
            "NORTH"
        ][
            "vehicles"
        ],

        traffic[
            "SOUTH"
        ][
            "vehicles"
        ],

        traffic[
            "EAST"
        ][
            "vehicles"
        ],

        traffic[
            "WEST"
        ][
            "vehicles"
        ],


        traffic[
            "NORTH"
        ][
            "queue"
        ],

        traffic[
            "SOUTH"
        ][
            "queue"
        ],

        traffic[
            "EAST"
        ][
            "queue"
        ],

        traffic[
            "WEST"
        ][
            "queue"
        ],


        traffic[
            "NORTH"
        ][
            "waiting"
        ],

        traffic[
            "SOUTH"
        ][
            "waiting"
        ],

        traffic[
            "EAST"
        ][
            "waiting"
        ],

        traffic[
            "WEST"
        ][
            "waiting"
        ],


        traffic[
            "NORTH"
        ][
            "speed"
        ],

        traffic[
            "SOUTH"
        ][
            "speed"
        ],

        traffic[
            "EAST"
        ][
            "speed"
        ],

        traffic[
            "WEST"
        ][
            "speed"
        ],


        priorities[
            "NORTH"
        ],

        priorities[
            "SOUTH"
        ],

        priorities[
            "EAST"
        ],

        priorities[
            "WEST"
        ],


        len(
            traffic[
                "NORTH"
            ][
                "ambulances"
            ]
        ),

        len(
            traffic[
                "SOUTH"
            ][
                "ambulances"
            ]
        ),

        len(
            traffic[
                "EAST"
            ][
                "ambulances"
            ]
        ),

        len(
            traffic[
                "WEST"
            ][
                "ambulances"
            ]
        ),


        sum(

            len(
                traffic[
                    d
                ][
                    "ambulances"
                ]
            )

            for d in DIRECTIONS

        ),


        current_green,

        selected,

        mode

    ])


    csv_file.flush()


# ============================================================
# STATUS
# ============================================================

def print_status(
    traffic,
    priorities,
    selected,
    mode
):

    now = (
        traci.simulation.getTime()
    )


    print()
    print("=" * 125)


    print(

        f"TIME={now:6.1f}s | "

        f"GREEN={current_green:<6} | "

        f"NEXT={selected:<6} | "

        f"MODE={mode}"

    )


    print("-" * 125)


    for direction in DIRECTIONS:

        data = traffic[
            direction
        ]


        print(

            f"{direction:<6} | "

            f"vehicles="
            f"{data['vehicles']:<3} | "

            f"queue="
            f"{data['queue']:<3} | "

            f"wait="
            f"{data['waiting']:7.1f}s | "

            f"speed="
            f"{data['speed']:5.2f} | "

            f"starvation="
            f"{get_starvation(direction, now):6.1f} | "

            f"priority="
            f"{priorities[direction]:7.1f} | "

            f"ambulance="
            f"{len(data['ambulances'])}"

        )


    print("-" * 125)


    if mode == "EMERGENCY":

        print(
            f"🚨 EMERGENCY PRIORITY -> {selected}"
        )

    else:

        print(
            f"🧠 NORMAL PRIORITY -> {selected}"
        )


    print("=" * 125)


# ============================================================
# MAIN
# ============================================================

def main():

    global current_green
    global green_started_at


    print()
    print("=" * 100)

    print(
        "🚦 INTELLI-TRAFFIC"
    )

    print(
        "Adaptive + Predictive + Emergency + Fairness"
    )

    print("=" * 100)

    print(
        f"SUMO CONFIG : {SUMO_CONFIG}"
    )

    print(
        f"TLS ID      : {TLS_ID}"
    )

    print(
        f"RESULTS     : {RESULTS_FILE}"
    )

    print()

    print(
        "TRANSITION LOGIC:"
    )

    print(
        "CURRENT GREEN + NEXT YELLOW"
    )

    print(
        "        ↓"
    )

    print(
        "NEXT GREEN + ALL OTHERS RED"
    )

    print("=" * 100)


    if not os.path.exists(
        SUMO_CONFIG
    ):

        print(
            "ERROR: SUMO configuration not found:"
        )

        print(
            SUMO_CONFIG
        )

        return


    sumo_cmd = [

        SUMO_BINARY,

        "-c",
        SUMO_CONFIG,

        "--start",

        "--delay",
        "100"

    ]


    try:

        traci.start(
            sumo_cmd
        )

    except Exception as e:

        print(
            "ERROR STARTING SUMO:"
        )

        print(
            repr(e)
        )

        return


    print(
        "SUMO connected successfully."
    )


    try:

        tls_ids = (
            traci.trafficlight
            .getIDList()
        )


        if TLS_ID not in tls_ids:

            raise RuntimeError(

                f"TLS '{TLS_ID}' not found. "
                f"Available TLS: {tls_ids}"

            )


        # ====================================================
        # BUILD N/S/E/W MAP
        # ====================================================

        build_tls_map()


        # ====================================================
        # CSV
        # ====================================================

        open_results()


        # ====================================================
        # INITIAL GREEN
        # ====================================================

        current_green = "NORTH"


        set_green(
            current_green
        )


        green_started_at = (
            traci.simulation.getTime()
        )


        last_served[
            current_green
        ] = (
            green_started_at
        )


        print()
        print(
            "INITIAL SIGNAL"
        )

        print(
            "🟢 NORTH = GREEN"
        )

        print(
            "🔴 SOUTH = RED"
        )

        print(
            "🔴 EAST  = RED"
        )

        print(
            "🔴 WEST  = RED"
        )


        last_decision = (
            -DECISION_INTERVAL
        )


        # ====================================================
        # MAIN LOOP
        # ====================================================

        while (

            traci.simulation
            .getTime()

            <

            SIMULATION_END

        ):

            traci.simulationStep()


            now = (
                traci.simulation
                .getTime()
            )


            if (

                now
                -
                last_decision

                <

                DECISION_INTERVAL

            ):

                continue


            last_decision = now


            # =================================================
            # TRAFFIC DATA
            # =================================================

            traffic = (
                collect_traffic()
            )


            update_history(
                traffic
            )


            # =================================================
            # PRIORITY
            # =================================================

            priorities = (
                calculate_priorities(

                    traffic,

                    now

                )
            )


            # =================================================
            # AMBULANCE
            # =================================================

            emergency_direction = (
                select_emergency_direction(
                    traffic
                )
            )


            # =================================================
            # SELECT DIRECTION
            # =================================================

            if (
                emergency_direction
                is not None
            ):

                selected = (
                    emergency_direction
                )

                mode = (
                    "EMERGENCY"
                )

            else:

                selected = (
                    select_normal_direction(

                        traffic,

                        priorities,

                        current_green

                    )
                )

                mode = (
                    "NORMAL"
                )


            # =================================================
            # STATUS
            # =================================================

            print_status(

                traffic,

                priorities,

                selected,

                mode

            )


            # =================================================
            # CSV
            # =================================================

            write_results(

                traffic,

                priorities,

                selected,

                mode

            )


            green_duration = (

                now
                -
                green_started_at

            )


            # =================================================
            # EMERGENCY
            # =================================================

            if (
                emergency_direction
                is not None
            ):

                # ---------------------------------------------
                # Ambulance is already on green.
                # Extend current green.
                # ---------------------------------------------

                if (
                    emergency_direction
                    ==
                    current_green
                ):

                    if (
                        green_duration
                        <
                        EMERGENCY_MAX_GREEN
                    ):

                        print(
                            "🚑 Ambulance detected "
                            f"on {current_green} "
                            "→ GREEN EXTENDED"
                        )

                        continue


                # ---------------------------------------------
                # Ambulance is waiting on another direction.
                # ---------------------------------------------

                elif (
                    green_duration
                    >=
                    MIN_GREEN
                ):

                    print()
                    print(
                        "🚨 EMERGENCY REQUEST"
                    )

                    print(
                        f"Current : {current_green}"
                    )

                    print(
                        f"Ambulance : "
                        f"{emergency_direction}"
                    )


                    switch_direction(

                        current_green,

                        emergency_direction,

                        emergency=True

                    )


                    continue


            # =================================================
            # NORMAL TRAFFIC
            # =================================================

            if selected is None:

                continue


            # =================================================
            # MINIMUM GREEN
            # =================================================

            if (
                green_duration
                <
                MIN_GREEN
            ):

                continue


            # =================================================
            # MAXIMUM GREEN
            #
            # FORCE ANOTHER ACTIVE DIRECTION
            # TO PREVENT STARVATION.
            # =================================================

            if (
                green_duration
                >=
                MAX_GREEN
            ):

                other_directions = [

                    direction

                    for direction
                    in DIRECTIONS

                    if (
                        direction
                        !=
                        current_green
                    )

                    and (

                        traffic[
                            direction
                        ][
                            "vehicles"
                        ]

                        +

                        traffic[
                            direction
                        ][
                            "queue"
                        ]

                        +

                        len(
                            traffic[
                                direction
                            ][
                                "ambulances"
                            ]
                        )

                    ) > 0

                ]


                if other_directions:

                    forced_next = max(

                        other_directions,

                        key=lambda d:
                            priorities[d]

                    )


                    print()
                    print(
                        "⏱ MAX GREEN REACHED"
                    )

                    print(
                        f"NEXT = {forced_next}"
                    )


                    switch_direction(

                        current_green,

                        forced_next,

                        emergency=False

                    )


                    continue


                # No other traffic.
                continue


            # =================================================
            # CURRENT DIRECTION
            # =================================================

            if (
                selected
                ==
                current_green
            ):

                continue


            # =================================================
            # NORMAL PRIORITY SWITCH
            # =================================================

            current_priority = (
                priorities[
                    current_green
                ]
            )


            selected_priority = (
                priorities[
                    selected
                ]
            )


            if (

                selected_priority

                >=

                current_priority
                *
                SIGNIFICANT_PRIORITY_FACTOR

            ):

                print()
                print(
                    "🧠 HIGHER PRIORITY DETECTED"
                )

                print(
                    f"{current_green} = "
                    f"{current_priority:.1f}"
                )

                print(
                    f"{selected} = "
                    f"{selected_priority:.1f}"
                )


                switch_direction(

                    current_green,

                    selected,

                    emergency=False

                )


                continue


        print()
        print("=" * 100)

        print(
            "SIMULATION FINISHED"
        )

        print(
            f"Results saved to:"
        )

        print(
            RESULTS_FILE
        )

        print("=" * 100)


    except KeyboardInterrupt:

        print()
        print(
            "Controller stopped."
        )


    except Exception as e:

        print()
        print("=" * 100)

        print(
            "CONTROLLER ERROR"
        )

        print(
            repr(e)
        )

        print("=" * 100)


    finally:

        try:

            if csv_file:

                csv_file.close()

        except Exception:

            pass


        try:

            traci.close()

        except Exception:

            pass


        print()
        print(
            "SUMO CLOSED"
        )


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":

    main()