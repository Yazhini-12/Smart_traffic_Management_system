import os
import subprocess
import sys


# ============================================================
# PATHS
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

NODES_FILE = os.path.join(BASE_DIR, "nodes.nod.xml")
EDGES_FILE = os.path.join(BASE_DIR, "edges.edg.xml")
NET_FILE = os.path.join(BASE_DIR, "sih_intersection.net.xml")


# ============================================================
# SUMO
# ============================================================

NETCONVERT = "netconvert"


# ============================================================
# NETWORK SIZE
# ============================================================

# Distance from intersection to outer node
ROAD_LENGTH = 600

# Three lanes in each direction
LANES = 3

# Road speed
SPEED = 13.89


# ============================================================
# CREATE NODES
# ============================================================

nodes_xml = f"""<?xml version="1.0" encoding="UTF-8"?>

<nodes>

    <!-- ================================================== -->
    <!-- CENTRAL INTERSECTION -->
    <!-- ================================================== -->

    <node
        id="J1"
        x="0"
        y="0"
        type="traffic_light"
        tlType="static"/>


    <!-- ================================================== -->
    <!-- NORTH -->
    <!-- ================================================== -->

    <node
        id="N"
        x="0"
        y="{ROAD_LENGTH}"
        type="priority"/>

    <node
        id="N_out"
        x="0"
        y="{ROAD_LENGTH + 100}"
        type="priority"/>


    <!-- ================================================== -->
    <!-- SOUTH -->
    <!-- ================================================== -->

    <node
        id="S"
        x="0"
        y="-{ROAD_LENGTH}"
        type="priority"/>

    <node
        id="S_out"
        x="0"
        y="-{ROAD_LENGTH + 100}"
        type="priority"/>


    <!-- ================================================== -->
    <!-- EAST -->
    <!-- ================================================== -->

    <node
        id="E"
        x="{ROAD_LENGTH}"
        y="0"
        type="priority"/>

    <node
        id="E_out"
        x="{ROAD_LENGTH + 100}"
        y="0"
        type="priority"/>


    <!-- ================================================== -->
    <!-- WEST -->
    <!-- ================================================== -->

    <node
        id="W"
        x="-{ROAD_LENGTH}"
        y="0"
        type="priority"/>

    <node
        id="W_out"
        x="-{ROAD_LENGTH + 100}"
        y="0"
        type="priority"/>

</nodes>
"""


# ============================================================
# CREATE EDGES
# ============================================================

edges_xml = f"""<?xml version="1.0" encoding="UTF-8"?>

<edges>

    <!-- ================================================== -->
    <!-- NORTH APPROACH -->
    <!-- ================================================== -->

    <edge
        id="N_in"
        from="N"
        to="J1"
        numLanes="{LANES}"
        speed="{SPEED}"
        priority="3"/>


    <!-- NORTH EXIT -->
    <edge
        id="N_out"
        from="J1"
        to="N_out"
        numLanes="{LANES}"
        speed="{SPEED}"
        priority="3"/>


    <!-- ================================================== -->
    <!-- SOUTH APPROACH -->
    <!-- ================================================== -->

    <edge
        id="S_in"
        from="S"
        to="J1"
        numLanes="{LANES}"
        speed="{SPEED}"
        priority="3"/>


    <!-- SOUTH EXIT -->
    <edge
        id="S_out"
        from="J1"
        to="S_out"
        numLanes="{LANES}"
        speed="{SPEED}"
        priority="3"/>


    <!-- ================================================== -->
    <!-- EAST APPROACH -->
    <!-- ================================================== -->

    <edge
        id="E_in"
        from="E"
        to="J1"
        numLanes="{LANES}"
        speed="{SPEED}"
        priority="3"/>


    <!-- EAST EXIT -->
    <edge
        id="E_out"
        from="J1"
        to="E_out"
        numLanes="{LANES}"
        speed="{SPEED}"
        priority="3"/>


    <!-- ================================================== -->
    <!-- WEST APPROACH -->
    <!-- ================================================== -->

    <edge
        id="W_in"
        from="W"
        to="J1"
        numLanes="{LANES}"
        speed="{SPEED}"
        priority="3"/>


    <!-- WEST EXIT -->
    <edge
        id="W_out"
        from="J1"
        to="W_out"
        numLanes="{LANES}"
        speed="{SPEED}"
        priority="3"/>

</edges>
"""


# ============================================================
# WRITE XML FILES
# ============================================================

with open(NODES_FILE, "w", encoding="utf-8") as f:
    f.write(nodes_xml)

with open(EDGES_FILE, "w", encoding="utf-8") as f:
    f.write(edges_xml)


print("==============================================")
print("SUMO NETWORK GENERATION")
print("==============================================")
print(f"Road length : {ROAD_LENGTH} m")
print(f"Lanes       : {LANES}")
print(f"Speed       : {SPEED} m/s")
print("Traffic TLS : J1")
print("==============================================")


# ============================================================
# RUN NETCONVERT
# ============================================================

command = [
    NETCONVERT,

    "--node-files",
    NODES_FILE,

    "--edge-files",
    EDGES_FILE,

    "--output-file",
    NET_FILE,

    # Traffic lights
    "--tls.set",
    "J1",

    "--tls.default-type",
    "static",

    "--tls.layout",
    "opposites",

    # Signal timing
    "--tls.green.time",
    "35",

    "--tls.yellow.time",
    "3",

    # Safety clearance
    "--tls.allred.time",
    "1",

    # Do not create separate left-turn phases
    "--tls.left-green.time",
    "0",

    # Road geometry
    "--default.lanewidth",
    "3.5",

    "--default.speed",
    str(SPEED),

    # Junction geometry
    "--default.junctions.radius",
    "12",

    "--default.junctions.keep-clear",
    "true",

    # Pedestrian infrastructure
    "--sidewalks.guess",
    "true",

    "--crossings.guess",
    "true",

    # Improve geometry
    "--geometry.remove",
    "false",

    "--no-turnarounds",

    "--verbose",
    "true"
]


print()
print("Running netconvert...")
print()

try:

    result = subprocess.run(
        command,
        cwd=BASE_DIR,
        check=True
    )

except FileNotFoundError:

    print()
    print("ERROR: netconvert was not found.")
    print()
    print("Make sure SUMO is installed and SUMO_HOME/bin")
    print("is available in your Windows PATH.")
    print()

    sys.exit(1)

except subprocess.CalledProcessError:

    print()
    print("ERROR: Network generation failed.")
    sys.exit(1)


print()
print("==============================================")
print("NETWORK CREATED SUCCESSFULLY")
print("==============================================")
print()
print(f"Created: {NET_FILE}")
print()
print("Traffic light ID: J1")
print("Road length: 600 meters")
print("Lanes: 3 per direction")
print()