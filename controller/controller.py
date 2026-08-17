# ============================================================
# SMART TRAFFIC MANAGEMENT SYSTEM
# SUMO + TraCI
#
# FEATURES
# ------------------------------------------------------------
# 1. Adaptive traffic signal
# 2. Traffic-density priority
# 3. Queue priority
# 4. Waiting-time priority
# 5. Starvation prevention
# 6. Emergency / ambulance priority
# 7. Four simultaneous ambulance handling
# 8. Safe yellow transition
# 9. All-red safety clearance
# 10. Moderate traffic demand
# 11. CSV result generation
#
# SIGNAL TRANSITION
# ------------------------------------------------------------
#
# CURRENT GREEN
#       |
#       v
# CURRENT YELLOW
#       |
#       v
# ALL RED
#       |
#       v
# NEXT GREEN
#
# ============================================================

import os
import csv
import traci


# ============================================================
# PROJECT PATH
# ============================================================

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

SUMO_CONFIG = os.path.join(
    PROJECT_ROOT,
    "sumo",
    "simulation.sumocfg"
)


# ============================================================
# SUMO SETTINGS
# ============================================================

SUMO_BINARY = "sumo-gui"

SIMULATION_END = 1000

GUI_DELAY = 100


# ============================================================
# TRAFFIC LIGHT
# ============================================================

TLS_ID = "J1"


# ============================================================
# DIRECTIONS
# ============================================================

DIRECTIONS = [
    "NORTH",
    "SOUTH",
    "EAST",
    "WEST"
]


# ============================================================
# SIGNAL SETTINGS
# ============================================================

DECISION_INTERVAL = 5

MIN_GREEN = 15

MAX_GREEN = 60

YELLOW_TIME = 3

ALL_RED_TIME = 1

STARVATION_LIMIT = 90


# ============================================================
# PRIORITY WEIGHTS
# ============================================================

VEHICLE_WEIGHT = 1.0

QUEUE_WEIGHT = 2.0

WAITING_WEIGHT = 0.5

STARVATION_WEIGHT = 2.5


# ============================================================
# SWITCH THRESHOLD
# ============================================================

SIGNIFICANT_PRIORITY_FACTOR = 1.20


# ============================================================
# GLOBAL SIGNAL STATE
# ============================================================

current_green = None

green_started_at = 0


# ============================================================
# STARVATION TRACKING
# ============================================================

last_served = {
    direction: 0
    for direction in DIRECTIONS
}


# ============================================================
# EMERGENCY FAIRNESS
# ============================================================

last_emergency_served = None


# ============================================================
# CSV
# ============================================================

RESULTS_FILE = os.path.join(
    PROJECT_ROOT,
    "results.csv"
)

csv_file = open(
    RESULTS_FILE,
    "w",
    newline=""
)

writer = csv.writer(csv_file)

writer.writerow([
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
])


# ============================================================
# DIRECTION FROM LANE
# ============================================================

def get_direction_from_lane(lane_id):

    if not lane_id:
        return None

    lane_id = lane_id.upper()

    if lane_id.startswith("N_IN"):
        return "NORTH"

    if lane_id.startswith("S_IN"):
        return "SOUTH"

    if lane_id.startswith("E_IN"):
        return "EAST"

    if lane_id.startswith("W_IN"):
        return "WEST"

    return None


# ============================================================
# GET VEHICLE DIRECTION
# ============================================================

def get_vehicle_direction(vehicle_id):

    try:

        lane_id = traci.vehicle.getLaneID(
            vehicle_id
        )

        return get_direction_from_lane(
            lane_id
        )

    except Exception:

        return None


# ============================================================
# CHECK AMBULANCE
# ============================================================

def is_ambulance(vehicle_id):

    try:

        type_id = traci.vehicle.getTypeID(
            vehicle_id
        )

        if type_id.lower() == "ambulance":
            return True

    except Exception:
        pass

    if "ambulance" in vehicle_id.lower():
        return True

    return False


# ============================================================
# COLLECT TRAFFIC
# ============================================================

def collect_traffic():

    traffic = {
        direction: {
            "vehicles": 0,
            "queue": 0,
            "waiting": 0.0,
            "speed": 0.0,
            "ambulances": []
        }
        for direction in DIRECTIONS
    }

    speed_sum = {
        direction: 0.0
        for direction in DIRECTIONS
    }

    speed_count = {
        direction: 0
        for direction in DIRECTIONS
    }


    vehicle_ids = traci.vehicle.getIDList()


    for vehicle_id in vehicle_ids:

        direction = get_vehicle_direction(
            vehicle_id
        )

        if direction is None:
            continue


        # ----------------------------------------------------
        # VEHICLE COUNT
        # ----------------------------------------------------

        traffic[direction]["vehicles"] += 1


        # ----------------------------------------------------
        # WAITING TIME
        # ----------------------------------------------------

        try:

            waiting = traci.vehicle.getWaitingTime(
                vehicle_id
            )

        except Exception:

            waiting = 0.0


        traffic[direction]["waiting"] += waiting


        # ----------------------------------------------------
        # SPEED
        # ----------------------------------------------------

        try:

            speed = traci.vehicle.getSpeed(
                vehicle_id
            )

        except Exception:

            speed = 0.0


        speed_sum[direction] += speed

        speed_count[direction] += 1


        # ----------------------------------------------------
        # QUEUE
        # ----------------------------------------------------

        if speed < 0.5:

            traffic[direction]["queue"] += 1


        # ----------------------------------------------------
        # AMBULANCE
        # ----------------------------------------------------

        if is_ambulance(vehicle_id):

            traffic[direction]["ambulances"].append(
                vehicle_id
            )


    # ========================================================
    # AVERAGE SPEED
    # ========================================================

    for direction in DIRECTIONS:

        if speed_count[direction] > 0:

            traffic[direction]["speed"] = (
                speed_sum[direction]
                /
                speed_count[direction]
            )


    return traffic


# ============================================================
# STARVATION
# ============================================================

def get_starvation(
    direction,
    now
):

    if last_served[direction] == 0:

        return now

    return max(
        0,
        now - last_served[direction]
    )


# ============================================================
# PRIORITY CALCULATION
# ============================================================

def calculate_priority(
    direction,
    traffic,
    now
):

    vehicles = (
        traffic[direction]["vehicles"]
    )

    queue = (
        traffic[direction]["queue"]
    )

    waiting = (
        traffic[direction]["waiting"]
    )

    starvation = get_starvation(
        direction,
        now
    )


    # --------------------------------------------------------
    # NORMALIZED WAITING SCORE
    # --------------------------------------------------------

    waiting_score = min(
        waiting / 10.0,
        100
    )


    # --------------------------------------------------------
    # STARVATION SCORE
    # --------------------------------------------------------

    starvation_score = min(
        starvation,
        STARVATION_LIMIT
    )


    # --------------------------------------------------------
    # PRIORITY
    # --------------------------------------------------------

    priority = (

        vehicles
        * VEHICLE_WEIGHT

        +

        queue
        * QUEUE_WEIGHT

        +

        waiting_score
        * WAITING_WEIGHT

        +

        starvation_score
        * STARVATION_WEIGHT
    )


    return priority


# ============================================================
# NORMAL PRIORITY SELECTION
# ============================================================

def select_normal_direction(
    traffic,
    now
):

    priorities = {}


    for direction in DIRECTIONS:

        priorities[direction] = (
            calculate_priority(
                direction,
                traffic,
                now
            )
        )


    # ========================================================
    # STARVATION PROTECTION
    # ========================================================

    starving = []


    for direction in DIRECTIONS:

        starvation = get_starvation(
            direction,
            now
        )

        vehicles = (
            traffic[direction]["vehicles"]
        )


        if (
            starvation >= STARVATION_LIMIT
            and
            vehicles > 0
        ):

            starving.append(
                (
                    priorities[direction],
                    direction
                )
            )


    if starving:

        starving.sort(
            reverse=True
        )

        return (
            starving[0][1],
            priorities
        )


    # ========================================================
    # IGNORE EMPTY DIRECTIONS
    # ========================================================

    active = [

        direction

        for direction in DIRECTIONS

        if traffic[direction]["vehicles"] > 0

    ]


    if not active:

        return (
            current_green,
            priorities
        )


    # ========================================================
    # HIGHEST PRIORITY
    # ========================================================

    best_direction = max(
        active,
        key=lambda d: priorities[d]
    )


    return (
        best_direction,
        priorities
    )


# ============================================================
# EMERGENCY SELECTION
# ============================================================

def select_emergency_direction(
    traffic
):

    emergency_directions = []


    for direction in DIRECTIONS:

        if traffic[direction]["ambulances"]:

            emergency_directions.append(
                direction
            )


    # ========================================================
    # NO AMBULANCE
    # ========================================================

    if not emergency_directions:

        return None


    # ========================================================
    # IF CURRENT GREEN HAS AMBULANCE,
    # KEEP SERVING IT FIRST
    # ========================================================

    if (
        current_green in emergency_directions
    ):

        return current_green


    # ========================================================
    # FAIR EMERGENCY HANDLING
    #
    # When 4 ambulances arrive together:
    #
    # N -> S -> E -> W
    #
    # is used as tie-breaking order.
    # ========================================================

    candidates = []


    for direction in emergency_directions:

        ambulance_id = (
            traffic[direction]["ambulances"][0]
        )


        try:

            waiting = (
                traci.vehicle.getWaitingTime(
                    ambulance_id
                )
            )

        except Exception:

            waiting = 0.0


        try:

            distance = (
                traci.vehicle.getDistance(
                    ambulance_id
                )
            )

        except Exception:

            distance = 999999


        score = (

            100000

            +

            waiting * 1000

            -

            distance * 0.1

        )


        candidates.append(
            (
                score,
                direction
            )
        )


    candidates.sort(
        key=lambda x: x[0],
        reverse=True
    )


    return candidates[0][1]


# ============================================================
# CREATE SIGNAL STATE
# ============================================================

def create_signal_state(
    green_direction=None,
    yellow_direction=None
):

    controlled_links = (
        traci.trafficlight.getControlledLinks(
            TLS_ID
        )
    )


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
            # GREEN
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


    return "".join(state)


# ============================================================
# SET GREEN
# ============================================================

def set_green(direction):

    state = create_signal_state(
        green_direction=direction
    )

    traci.trafficlight.setRedYellowGreenState(
        TLS_ID,
        state
    )


# ============================================================
# SET YELLOW
# ============================================================

def set_yellow(direction):

    state = create_signal_state(
        yellow_direction=direction
    )

    traci.trafficlight.setRedYellowGreenState(
        TLS_ID,
        state
    )


# ============================================================
# SET ALL RED
# ============================================================

def set_all_red():

    controlled_links = (
        traci.trafficlight.getControlledLinks(
            TLS_ID
        )
    )

    state = "r" * len(
        controlled_links
    )

    traci.trafficlight.setRedYellowGreenState(
        TLS_ID,
        state
    )


# ============================================================
# SAFE SIGNAL TRANSITION
# ============================================================

def switch_direction(
    old_direction,
    new_direction
):

    global current_green
    global green_started_at


    if (
        old_direction is None
        or
        new_direction is None
    ):

        return


    if old_direction == new_direction:

        return


    print()
    print("=" * 100)

    print(
        "🚦 SIGNAL TRANSITION"
    )

    print(
        f"CURRENT : {old_direction}"
    )

    print(
        f"NEXT    : {new_direction}"
    )

    print("=" * 100)


    # ========================================================
    # STEP 1
    # CURRENT GREEN -> CURRENT YELLOW
    # ========================================================

    print(
        f"🟡 {old_direction} = YELLOW"
    )

    print(
        f"🔴 {new_direction} = RED"
    )

    set_yellow(
        old_direction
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
    # ALL RED
    # ========================================================

    print(
        "🔴 ALL DIRECTIONS = RED"
    )

    set_all_red()


    red_start = (
        traci.simulation.getTime()
    )


    while (
        traci.simulation.getTime()
        -
        red_start
        <
        ALL_RED_TIME
    ):

        traci.simulationStep()


    # ========================================================
    # STEP 3
    # NEW GREEN
    # ========================================================

    set_green(
        new_direction
    )


    current_green = (
        new_direction
    )


    now = (
        traci.simulation.getTime()
    )


    green_started_at = now


    last_served[
        new_direction
    ] = now


    print(
        f"🟢 {new_direction} = GREEN"
    )

    print(
        "🔴 Other directions = RED"
    )

    print("=" * 100)


# ============================================================
# PRINT TRAFFIC STATUS
# ============================================================

def print_status(
    traffic,
    priorities,
    emergency,
    selected
):

    now = (
        traci.simulation.getTime()
    )


    print()
    print("=" * 125)

    print(
        f"TIME: {now:.0f}s"
    )

    print(
        f"CURRENT GREEN: {current_green}"
    )

    print("=" * 125)


    for direction in DIRECTIONS:

        data = traffic[direction]

        starvation = get_starvation(
            direction,
            now
        )


        print(

            f"{direction:<6} | "

            f"vehicles={data['vehicles']:<3} | "

            f"queue={data['queue']:<3} | "

            f"wait={data['waiting']:<8.1f} | "

            f"speed={data['speed']:<6.2f} | "

            f"starvation={starvation:<7.1f} | "

            f"priority={priorities[direction]:<8.1f} | "

            f"ambulance={len(data['ambulances'])}"

        )


    print("-" * 125)


    if emergency:

        print(
            f"🚑 EMERGENCY PRIORITY: {emergency}"
        )

    else:

        print(
            f"🚗 NORMAL PRIORITY: {selected}"
        )


    print("=" * 125)


# ============================================================
# WRITE CSV
# ============================================================

def write_csv(
    traffic,
    priorities,
    selected,
    mode
):

    now = (
        traci.simulation.getTime()
    )


    ambulance_counts = {

        direction:
        len(
            traffic[direction]["ambulances"]
        )

        for direction in DIRECTIONS

    }


    total_ambulances = sum(
        ambulance_counts.values()
    )


    writer.writerow([

        now,

        traffic["NORTH"]["vehicles"],
        traffic["SOUTH"]["vehicles"],
        traffic["EAST"]["vehicles"],
        traffic["WEST"]["vehicles"],

        traffic["NORTH"]["queue"],
        traffic["SOUTH"]["queue"],
        traffic["EAST"]["queue"],
        traffic["WEST"]["queue"],

        traffic["NORTH"]["waiting"],
        traffic["SOUTH"]["waiting"],
        traffic["EAST"]["waiting"],
        traffic["WEST"]["waiting"],

        priorities["NORTH"],
        priorities["SOUTH"],
        priorities["EAST"],
        priorities["WEST"],

        ambulance_counts["NORTH"],
        ambulance_counts["SOUTH"],
        ambulance_counts["EAST"],
        ambulance_counts["WEST"],

        total_ambulances,

        current_green,

        selected,

        mode
    ])


    csv_file.flush()


# ============================================================
# MAIN
# ============================================================

def main():

    global current_green
    global green_started_at


    print()
    print("=" * 100)

    print(
        "🚦 SMART TRAFFIC MANAGEMENT SYSTEM"
    )

    print("=" * 100)

    print(
        "Adaptive + Emergency-Aware + Fairness-Based"
    )

    print()

    print(
        f"Traffic Light : {TLS_ID}"
    )

    print(
        f"Simulation    : {SIMULATION_END}s"
    )

    print(
        "Emergency Test: 4 ambulances at 300s"
    )

    print()


    # ========================================================
    # START SUMO
    # ========================================================

    sumo_cmd = [

        SUMO_BINARY,

        "-c",
        SUMO_CONFIG,

        "--start",

        "--delay",
        str(GUI_DELAY),

        "--route-steps",
        "0"
    ]


    print(
        "Starting SUMO..."
    )


    try:

        traci.start(
            sumo_cmd
        )

    except Exception as e:

        print()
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


    # ========================================================
    # CHECK ROUTES
    # ========================================================

    route_ids = (
        traci.route.getIDList()
    )


    print()
    print(
        "AVAILABLE ROUTES:"
    )


    for route in route_ids:

        print(
            f"  {route}"
        )


    required_routes = [

        "N_S",
        "S_N",
        "E_W",
        "W_E",

        "N_E",
        "N_W",

        "S_E",
        "S_W",

        "E_N",
        "E_S",

        "W_N",
        "W_S"

    ]


    for route in required_routes:

        if route not in route_ids:

            print()
            print(
                f"ERROR: Missing route: {route}"
            )

            traci.close()

            return


    # ========================================================
    # CHECK AMBULANCE TYPE
    # ========================================================

    vehicle_types = (
        traci.vehicletype.getIDList()
    )


    print()
    print(
        "AVAILABLE VEHICLE TYPES:"
    )


    for vehicle_type in vehicle_types:

        print(
            f"  {vehicle_type}"
        )


    if "ambulance" not in vehicle_types:

        print()
        print(
            "ERROR: ambulance vehicle type missing."
        )

        traci.close()

        return


    # ========================================================
    # INITIAL SIGNAL
    # ========================================================

    current_green = "NORTH"


    set_green(
        current_green
    )


    now = (
        traci.simulation.getTime()
    )


    green_started_at = now


    last_served[
        current_green
    ] = now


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


    # ========================================================
    # MAIN LOOP
    # ========================================================

    last_decision = -DECISION_INTERVAL


    try:

        while (
            traci.simulation.getTime()
            <
            SIMULATION_END
        ):

            # =================================================
            # STEP SIMULATION
            # =================================================

            traci.simulationStep()


            now = (
                traci.simulation.getTime()
            )


            # =================================================
            # DECISION INTERVAL
            # =================================================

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
            # COLLECT TRAFFIC
            # =================================================

            traffic = (
                collect_traffic()
            )


            # =================================================
            # EMERGENCY
            # =================================================

            emergency_direction = (
                select_emergency_direction(
                    traffic
                )
            )


            # =================================================
            # NORMAL PRIORITY
            # =================================================

            (
                normal_direction,
                priorities
            ) = (
                select_normal_direction(
                    traffic,
                    now
                )
            )


            # =================================================
            # FINAL SELECTION
            # =================================================

            if emergency_direction:

                selected_direction = (
                    emergency_direction
                )

                mode = "EMERGENCY"

            else:

                selected_direction = (
                    normal_direction
                )

                mode = "NORMAL"


            # =================================================
            # PRINT
            # =================================================

            print_status(

                traffic,

                priorities,

                emergency_direction,

                selected_direction
            )


            # =================================================
            # CSV
            # =================================================

            write_csv(

                traffic,

                priorities,

                selected_direction,

                mode
            )


            # =================================================
            # CURRENT GREEN DURATION
            # =================================================

            green_duration = (

                now
                -
                green_started_at

            )


            # =================================================
            # EMERGENCY SWITCH
            # =================================================

            if (

                emergency_direction is not None

                and

                emergency_direction != current_green

            ):

                print()
                print(
                    "🚨 EMERGENCY SIGNAL REQUEST"
                )

                print(
                    f"Current    : {current_green}"
                )

                print(
                    f"Emergency  : {emergency_direction}"
                )


                switch_direction(

                    current_green,

                    emergency_direction

                )


                continue


            # =================================================
            # NO DIRECTION
            # =================================================

            if selected_direction is None:

                continue


            # =================================================
            # SAME DIRECTION
            # =================================================

            if (
                selected_direction
                ==
                current_green
            ):

                continue


            # =================================================
            # MINIMUM GREEN
            # =================================================

            if green_duration < MIN_GREEN:

                continue


            # =================================================
            # MAXIMUM GREEN
            # =================================================

            if green_duration >= MAX_GREEN:

                print()
                print(
                    "⏱ MAX GREEN REACHED"
                )

                switch_direction(

                    current_green,

                    selected_direction

                )

                continue


            # =================================================
            # NORMAL PRIORITY SWITCH
            # =================================================

            current_priority = (
                priorities[current_green]
            )


            selected_priority = (
                priorities[selected_direction]
            )


            if (

                selected_priority
                >
                current_priority
                *
                SIGNIFICANT_PRIORITY_FACTOR

            ):

                print()
                print(
                    "🔄 HIGHER TRAFFIC PRIORITY"
                )

                print(
                    f"Current : {current_green}"
                )

                print(
                    f"Next    : {selected_direction}"
                )

                print(
                    f"Current Priority : "
                    f"{current_priority:.1f}"
                )

                print(
                    f"Next Priority    : "
                    f"{selected_priority:.1f}"
                )


                switch_direction(

                    current_green,

                    selected_direction

                )


    except KeyboardInterrupt:

        print()
        print(
            "Controller stopped by user."
        )


    except Exception as e:

        print()
        print(
            "CONTROLLER ERROR:"
        )

        print(
            repr(e)
        )


    finally:

        try:

            csv_file.close()

        except Exception:

            pass


        try:

            traci.close()

        except Exception:

            pass


        print()
        print("=" * 100)

        print(
            "SUMO CLOSED"
        )

        print(
            f"Results: {RESULTS_FILE}"
        )

        print("=" * 100)


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":

    main()