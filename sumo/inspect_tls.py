#inspect_tls.py
import os
import traci


# ============================================================
# SUMO CONFIG
# ============================================================

SUMO_CONFIG = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "simulation.sumocfg"
)


# ============================================================
# START SUMO
# ============================================================

print("Starting SUMO...")

traci.start([
    "sumo",
    "-c",
    SUMO_CONFIG
])

print("Connected!\n")


# ============================================================
# TRAFFIC LIGHT INFORMATION
# ============================================================

tls_id = "J1"

print("======================================")
print("TRAFFIC LIGHT:", tls_id)
print("======================================")

controlled_links = traci.trafficlight.getControlledLinks(tls_id)

print("\nCONTROLLED LINKS")
print("--------------------------------------")

for index, links in enumerate(controlled_links):

    print(f"\nSignal index {index}:")

    for link in links:

        if link:

            incoming_lane = link[0]
            outgoing_lane = link[1]

            print(
                f"  {incoming_lane}  -->  {outgoing_lane}"
            )


# ============================================================
# TRAFFIC LIGHT PROGRAM
# ============================================================

print("\n\nTRAFFIC LIGHT PHASES")
print("--------------------------------------")

programs = traci.trafficlight.getAllProgramLogics(tls_id)

for program in programs:

    print("\nProgram:", program.programID)

    for i, phase in enumerate(program.phases):

        print(
            f"Phase {i}: "
            f"duration={phase.duration}s"
        )

        print(
            f"        state={phase.state}"
        )


# ============================================================
# CLOSE
# ============================================================

traci.close()

print("\nSUMO closed.")