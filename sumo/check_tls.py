#check_tls.py
import os
import traci


# ============================================================
# PATHS
# ============================================================

SUMO_DIR = os.path.dirname(os.path.abspath(__file__))

SUMO_CONFIG = os.path.join(
    SUMO_DIR,
    "simulation.sumocfg"
)


# ============================================================
# START SUMO
# ============================================================

print("Starting SUMO-GUI...")

traci.start([
    "sumo-gui",
    "-c",
    SUMO_CONFIG,
    "--start"
])

print("Connected to SUMO!")


# ============================================================
# GET TRAFFIC LIGHTS
# ============================================================

print("\n========== TRAFFIC LIGHTS ==========")

tls_ids = traci.trafficlight.getIDList()

print("Traffic light IDs:")
print(tls_ids)


# ============================================================
# INSPECT EACH TRAFFIC LIGHT
# ============================================================

for tls_id in tls_ids:

    print("\n--------------------------------")
    print("TLS ID:", tls_id)
    print("--------------------------------")

    # Current phase
    current_phase = traci.trafficlight.getPhase(tls_id)

    print("Current phase:", current_phase)

    # Current program
    program = traci.trafficlight.getProgram(tls_id)

    print("Current program:", program)

    # Complete traffic light programs
    programs = traci.trafficlight.getAllProgramLogics(tls_id)

    for logic in programs:

        print("\nProgram ID:", logic.programID)

        print("Type:", logic.type)

        print("Phases:")

        for i, phase in enumerate(logic.phases):

            print(
                f"  Phase {i}: "
                f"duration={phase.duration}s "
                f"state={phase.state}"
            )


# ============================================================
# CLOSE SUMO
# ============================================================

print("\nClosing SUMO...")

traci.close()

print("Done.")