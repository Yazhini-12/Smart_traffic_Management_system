import os
import sys
import pygame
import traci


# ============================================================
# INTELLI-TRAFFIC
# Custom Pygame GUI + SUMO + TraCI
# ============================================================


# ============================================================
# PROJECT PATHS
# ============================================================

GUI_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(GUI_DIR)
SUMO_DIR = os.path.join(PROJECT_DIR, "sumo")

SUMO_CONFIG = os.path.join(
    SUMO_DIR,
    "simulation.sumocfg"
)


# ============================================================
# SUMO CONFIGURATION
# ============================================================

SUMO_BINARY = "sumo"


# ============================================================
# PYGAME CONFIGURATION
# ============================================================

WIDTH = 1400
HEIGHT = 850

FPS = 60

pygame.init()

screen = pygame.display.set_mode(
    (WIDTH, HEIGHT)
)

pygame.display.set_caption(
    "INTELLI-TRAFFIC | Smart Traffic Management System"
)

clock = pygame.time.Clock()


# ============================================================
# COLORS
# ============================================================

GRASS = (48, 145, 52)

ROAD = (35, 35, 35)

ROAD_DARK = (20, 20, 20)

ROAD_BORDER = (10, 10, 10)

LANE_LINE = (210, 210, 210)

WHITE = (255, 255, 255)

BLACK = (0, 0, 0)

GREY = (120, 120, 120)

LIGHT_GREY = (190, 190, 190)

BLUE = (35, 95, 220)

LIGHT_BLUE = (100, 180, 235)

ORANGE = (245, 135, 20)

RED = (235, 35, 35)

GREEN = (0, 210, 70)

YELLOW = (255, 210, 20)

DARK_RED = (80, 15, 15)

DARK_GREEN = (15, 75, 25)

DARK_YELLOW = (90, 75, 15)

PURPLE = (150, 70, 220)


# ============================================================
# FONTS
# ============================================================

FONT_SMALL = pygame.font.SysFont(
    "Arial",
    17
)

FONT_MEDIUM = pygame.font.SysFont(
    "Arial",
    22,
    bold=True
)

FONT_LARGE = pygame.font.SysFont(
    "Arial",
    28,
    bold=True
)

FONT_TITLE = pygame.font.SysFont(
    "Arial",
    32,
    bold=True
)


# ============================================================
# ROAD CONFIGURATION
# ============================================================

ROAD_WIDTH = 300

CENTER_X = WIDTH // 2
CENTER_Y = HEIGHT // 2


# ============================================================
# SUMO WORLD SCALE
#
# Your network has approximately 600m roads.
# This scale makes the road/intersection large in the GUI.
# ============================================================

WORLD_HALF_SIZE = 700

SCALE_X = (WIDTH - 80) / (WORLD_HALF_SIZE * 2)
SCALE_Y = (HEIGHT - 80) / (WORLD_HALF_SIZE * 2)

SCALE = min(
    SCALE_X,
    SCALE_Y
)


# ============================================================
# WORLD TO SCREEN
# ============================================================

def world_to_screen(x, y):

    screen_x = CENTER_X + (x * SCALE)

    screen_y = CENTER_Y - (y * SCALE)

    return (
        int(screen_x),
        int(screen_y)
    )


# ============================================================
# BACKGROUND
# ============================================================

def draw_background():

    screen.fill(GRASS)


# ============================================================
# ROAD
# ============================================================

def draw_roads():

    # Horizontal road

    horizontal_road = pygame.Rect(
        0,
        CENTER_Y - ROAD_WIDTH // 2,
        WIDTH,
        ROAD_WIDTH
    )

    pygame.draw.rect(
        screen,
        ROAD,
        horizontal_road
    )

    # Vertical road

    vertical_road = pygame.Rect(
        CENTER_X - ROAD_WIDTH // 2,
        0,
        ROAD_WIDTH,
        HEIGHT
    )

    pygame.draw.rect(
        screen,
        ROAD,
        vertical_road
    )


# ============================================================
# ROAD BORDER
# ============================================================

def draw_road_borders():

    # Horizontal top

    pygame.draw.line(
        screen,
        ROAD_BORDER,
        (0, CENTER_Y - ROAD_WIDTH // 2),
        (WIDTH, CENTER_Y - ROAD_WIDTH // 2),
        6
    )

    # Horizontal bottom

    pygame.draw.line(
        screen,
        ROAD_BORDER,
        (0, CENTER_Y + ROAD_WIDTH // 2),
        (WIDTH, CENTER_Y + ROAD_WIDTH // 2),
        6
    )

    # Vertical left

    pygame.draw.line(
        screen,
        ROAD_BORDER,
        (CENTER_X - ROAD_WIDTH // 2, 0),
        (CENTER_X - ROAD_WIDTH // 2, HEIGHT),
        6
    )

    # Vertical right

    pygame.draw.line(
        screen,
        ROAD_BORDER,
        (CENTER_X + ROAD_WIDTH // 2, 0),
        (CENTER_X + ROAD_WIDTH // 2, HEIGHT),
        6
    )


# ============================================================
# LANE MARKINGS
# ============================================================

def draw_lane_markings():

    # ========================================================
    # HORIZONTAL ROAD
    # ========================================================

    horizontal_lane_y = [
        CENTER_Y - 75,
        CENTER_Y,
        CENTER_Y + 75
    ]

    for y in horizontal_lane_y:

        for x in range(0, WIDTH, 55):

            pygame.draw.rect(
                screen,
                LANE_LINE,
                (
                    x,
                    y,
                    30,
                    3
                )
            )

    # ========================================================
    # VERTICAL ROAD
    # ========================================================

    vertical_lane_x = [
        CENTER_X - 75,
        CENTER_X,
        CENTER_X + 75
    ]

    for x in vertical_lane_x:

        for y in range(0, HEIGHT, 55):

            pygame.draw.rect(
                screen,
                LANE_LINE,
                (
                    x,
                    y,
                    3,
                    30
                )
            )


# ============================================================
# INTERSECTION
# ============================================================

def draw_intersection():

    intersection = pygame.Rect(
        CENTER_X - ROAD_WIDTH // 2,
        CENTER_Y - ROAD_WIDTH // 2,
        ROAD_WIDTH,
        ROAD_WIDTH
    )

    pygame.draw.rect(
        screen,
        ROAD,
        intersection
    )


# ============================================================
# STOP LINES
# ============================================================

def draw_stop_lines():

    line_width = 8

    # North

    pygame.draw.line(
        screen,
        WHITE,
        (
            CENTER_X - ROAD_WIDTH // 2,
            CENTER_Y - 155
        ),
        (
            CENTER_X + ROAD_WIDTH // 2,
            CENTER_Y - 155
        ),
        line_width
    )

    # South

    pygame.draw.line(
        screen,
        WHITE,
        (
            CENTER_X - ROAD_WIDTH // 2,
            CENTER_Y + 155
        ),
        (
            CENTER_X + ROAD_WIDTH // 2,
            CENTER_Y + 155
        ),
        line_width
    )

    # East

    pygame.draw.line(
        screen,
        WHITE,
        (
            CENTER_X + 155,
            CENTER_Y - ROAD_WIDTH // 2
        ),
        (
            CENTER_X + 155,
            CENTER_Y + ROAD_WIDTH // 2
        ),
        line_width
    )

    # West

    pygame.draw.line(
        screen,
        WHITE,
        (
            CENTER_X - 155,
            CENTER_Y - ROAD_WIDTH // 2
        ),
        (
            CENTER_X - 155,
            CENTER_Y + ROAD_WIDTH // 2
        ),
        line_width
    )


# ============================================================
# VEHICLE TYPE COLOR
# ============================================================

def get_vehicle_color(type_id):

    type_id = type_id.lower()

    if "ambulance" in type_id:
        return WHITE

    if "motorcycle" in type_id:
        return BLUE

    if "bus" in type_id:
        return ORANGE

    if "truck" in type_id:
        return GREY

    return BLUE


# ============================================================
# DRAW NORMAL CAR
# ============================================================

def draw_car(
    surface,
    x,
    y,
    angle,
    color=BLUE
):

    width = 17
    length = 38

    car = pygame.Surface(
        (
            length + 10,
            width + 10
        ),
        pygame.SRCALPHA
    )

    # --------------------------------------------------------
    # BODY
    # --------------------------------------------------------

    pygame.draw.rect(
        car,
        color,
        (
            5,
            5,
            length,
            width
        ),
        border_radius=5
    )

    # --------------------------------------------------------
    # FRONT WINDOW
    # --------------------------------------------------------

    pygame.draw.rect(
        car,
        LIGHT_BLUE,
        (
            27,
            8,
            11,
            11
        ),
        border_radius=2
    )

    # --------------------------------------------------------
    # REAR WINDOW
    # --------------------------------------------------------

    pygame.draw.rect(
        car,
        LIGHT_BLUE,
        (
            11,
            8,
            10,
            11
        ),
        border_radius=2
    )

    # --------------------------------------------------------
    # WHEELS
    # --------------------------------------------------------

    pygame.draw.circle(
        car,
        BLACK,
        (10, 5),
        4
    )

    pygame.draw.circle(
        car,
        BLACK,
        (10, 22),
        4
    )

    pygame.draw.circle(
        car,
        BLACK,
        (37, 5),
        4
    )

    pygame.draw.circle(
        car,
        BLACK,
        (37, 22),
        4
    )

    # --------------------------------------------------------
    # ROTATE
    # --------------------------------------------------------

    rotated = pygame.transform.rotate(
        car,
        angle
    )

    rect = rotated.get_rect(
        center=(x, y)
    )

    surface.blit(
        rotated,
        rect
    )


# ============================================================
# DRAW MOTORCYCLE
# ============================================================

def draw_motorcycle(
    surface,
    x,
    y,
    angle
):

    bike = pygame.Surface(
        (30, 24),
        pygame.SRCALPHA
    )

    # Wheels

    pygame.draw.circle(
        bike,
        BLACK,
        (6, 12),
        5
    )

    pygame.draw.circle(
        bike,
        BLACK,
        (24, 12),
        5
    )

    # Body

    pygame.draw.line(
        bike,
        BLUE,
        (6, 12),
        (15, 7),
        4
    )

    pygame.draw.line(
        bike,
        BLUE,
        (15, 7),
        (24, 12),
        4
    )

    pygame.draw.circle(
        bike,
        LIGHT_BLUE,
        (15, 7),
        4
    )

    # Rotate

    rotated = pygame.transform.rotate(
        bike,
        angle
    )

    rect = rotated.get_rect(
        center=(x, y)
    )

    surface.blit(
        rotated,
        rect
    )


# ============================================================
# DRAW BUS
# ============================================================

def draw_bus(
    surface,
    x,
    y,
    angle
):

    bus = pygame.Surface(
        (60, 28),
        pygame.SRCALPHA
    )

    # Body

    pygame.draw.rect(
        bus,
        ORANGE,
        (
            2,
            2,
            56,
            24
        ),
        border_radius=5
    )

    # Windows

    for i in range(5):

        pygame.draw.rect(
            bus,
            LIGHT_BLUE,
            (
                8 + i * 9,
                6,
                7,
                10
            ),
            border_radius=1
        )

    # Wheels

    pygame.draw.circle(
        bus,
        BLACK,
        (11, 25),
        4
    )

    pygame.draw.circle(
        bus,
        BLACK,
        (49, 25),
        4
    )

    # Rotate

    rotated = pygame.transform.rotate(
        bus,
        angle
    )

    rect = rotated.get_rect(
        center=(x, y)
    )

    surface.blit(
        rotated,
        rect
    )


# ============================================================
# DRAW TRUCK
# ============================================================

def draw_truck(
    surface,
    x,
    y,
    angle
):

    truck = pygame.Surface(
        (58, 28),
        pygame.SRCALPHA
    )

    # Cargo body

    pygame.draw.rect(
        truck,
        GREY,
        (
            2,
            3,
            38,
            22
        ),
        border_radius=2
    )

    # Cabin

    pygame.draw.rect(
        truck,
        BLUE,
        (
            40,
            5,
            16,
            20
        ),
        border_radius=3
    )

    # Window

    pygame.draw.rect(
        truck,
        LIGHT_BLUE,
        (
            43,
            8,
            9,
            7
        )
    )

    # Wheels

    pygame.draw.circle(
        truck,
        BLACK,
        (12, 26),
        4
    )

    pygame.draw.circle(
        truck,
        BLACK,
        (45, 26),
        4
    )

    # Rotate

    rotated = pygame.transform.rotate(
        truck,
        angle
    )

    rect = rotated.get_rect(
        center=(x, y)
    )

    surface.blit(
        rotated,
        rect
    )


# ============================================================
# DRAW AMBULANCE
# ============================================================

def draw_ambulance(
    surface,
    x,
    y,
    angle
):

    ambulance = pygame.Surface(
        (60, 30),
        pygame.SRCALPHA
    )

    # ========================================================
    # WHITE BODY
    # ========================================================

    pygame.draw.rect(
        ambulance,
        WHITE,
        (
            2,
            2,
            56,
            26
        ),
        border_radius=5
    )

    # ========================================================
    # RED STRIPE
    # ========================================================

    pygame.draw.rect(
        ambulance,
        RED,
        (
            2,
            18,
            56,
            7
        )
    )

    # ========================================================
    # MEDICAL CROSS
    # ========================================================

    pygame.draw.rect(
        ambulance,
        GREEN,
        (
            24,
            6,
            12,
            4
        )
    )

    pygame.draw.rect(
        ambulance,
        GREEN,
        (
            28,
            2,
            4,
            12
        )
    )

    # ========================================================
    # WINDOWS
    # ========================================================

    pygame.draw.rect(
        ambulance,
        LIGHT_BLUE,
        (
            6,
            6,
            12,
            9
        ),
        border_radius=2
    )

    pygame.draw.rect(
        ambulance,
        LIGHT_BLUE,
        (
            42,
            6,
            10,
            9
        ),
        border_radius=2
    )

    # ========================================================
    # WHEELS
    # ========================================================

    pygame.draw.circle(
        ambulance,
        BLACK,
        (12, 28),
        4
    )

    pygame.draw.circle(
        ambulance,
        BLACK,
        (48, 28),
        4
    )

    # ========================================================
    # FLASHING LIGHTS
    # ========================================================

    current_time = pygame.time.get_ticks()

    flash = (current_time // 180) % 2

    if flash == 0:

        left_color = RED
        right_color = YELLOW

    else:

        left_color = YELLOW
        right_color = RED

    pygame.draw.circle(
        ambulance,
        left_color,
        (8, 2),
        5
    )

    pygame.draw.circle(
        ambulance,
        right_color,
        (52, 2),
        5
    )

    # ========================================================
    # ROTATE
    # ========================================================

    rotated = pygame.transform.rotate(
        ambulance,
        angle
    )

    rect = rotated.get_rect(
        center=(x, y)
    )

    surface.blit(
        rotated,
        rect
    )


# ============================================================
# DRAW VEHICLE
# ============================================================

def draw_vehicle(vehicle_id):

    try:

        x, y = traci.vehicle.getPosition(
            vehicle_id
        )

        angle = traci.vehicle.getAngle(
            vehicle_id
        )

        type_id = traci.vehicle.getTypeID(
            vehicle_id
        )

    except traci.TraCIException:

        return

    screen_x, screen_y = world_to_screen(
        x,
        y
    )

    # --------------------------------------------------------
    # Ignore vehicles outside GUI
    # --------------------------------------------------------

    if screen_x < -100:
        return

    if screen_x > WIDTH + 100:
        return

    if screen_y < -100:
        return

    if screen_y > HEIGHT + 100:
        return

    type_lower = type_id.lower()

    # SUMO angle -> Pygame angle

    pygame_angle = -angle

    # --------------------------------------------------------
    # AMBULANCE
    # --------------------------------------------------------

    if "ambulance" in type_lower:

        draw_ambulance(
            screen,
            screen_x,
            screen_y,
            pygame_angle
        )

    # --------------------------------------------------------
    # MOTORCYCLE
    # --------------------------------------------------------

    elif "motorcycle" in type_lower:

        draw_motorcycle(
            screen,
            screen_x,
            screen_y,
            pygame_angle
        )

    # --------------------------------------------------------
    # BUS
    # --------------------------------------------------------

    elif "bus" in type_lower:

        draw_bus(
            screen,
            screen_x,
            screen_y,
            pygame_angle
        )

    # --------------------------------------------------------
    # TRUCK
    # --------------------------------------------------------

    elif "truck" in type_lower:

        draw_truck(
            screen,
            screen_x,
            screen_y,
            pygame_angle
        )

    # --------------------------------------------------------
    # NORMAL CAR
    # --------------------------------------------------------

    else:

        draw_car(
            screen,
            screen_x,
            screen_y,
            pygame_angle,
            BLUE
        )


# ============================================================
# TRAFFIC LIGHT
# ============================================================

def draw_signal_unit(
    x,
    y,
    state
):

    # Housing

    pygame.draw.rect(
        screen,
        BLACK,
        (
            x - 17,
            y - 48,
            34,
            96
        ),
        border_radius=7
    )

    state = state.lower()

    # Default

    red = DARK_RED
    yellow = DARK_YELLOW
    green = DARK_GREEN

    if state == "r":

        red = RED

    elif state == "y":

        yellow = YELLOW

    elif state == "g":

        green = GREEN

    # Red

    pygame.draw.circle(
        screen,
        red,
        (x, y - 30),
        10
    )

    # Yellow

    pygame.draw.circle(
        screen,
        yellow,
        (x, y),
        10
    )

    # Green

    pygame.draw.circle(
        screen,
        green,
        (x, y + 30),
        10
    )


# ============================================================
# GET SUMO TRAFFIC LIGHT STATE
# ============================================================

def get_tls_state():

    try:

        state = traci.trafficlight.getRedYellowGreenState(
            "J1"
        )

        if not state:

            return "r"

        # Green has highest display priority

        if "G" in state:

            return "g"

        if "g" in state:

            return "g"

        if "Y" in state:

            return "y"

        if "y" in state:

            return "y"

        return "r"

    except:

        return "r"


# ============================================================
# DRAW TRAFFIC LIGHTS
# ============================================================

def draw_signals():

    state = get_tls_state()

    signal_offset = 185

    # North

    draw_signal_unit(
        CENTER_X,
        CENTER_Y - signal_offset,
        state
    )

    # South

    draw_signal_unit(
        CENTER_X,
        CENTER_Y + signal_offset,
        state
    )

    # East

    draw_signal_unit(
        CENTER_X + signal_offset,
        CENTER_Y,
        state
    )

    # West

    draw_signal_unit(
        CENTER_X - signal_offset,
        CENTER_Y,
        state
    )


# ============================================================
# VEHICLE COUNTS
# ============================================================

def get_vehicle_counts():

    counts = {

        "car": 0,

        "motorcycle": 0,

        "bus": 0,

        "truck": 0,

        "ambulance": 0

    }

    try:

        vehicle_ids = traci.vehicle.getIDList()

        for vehicle_id in vehicle_ids:

            type_id = traci.vehicle.getTypeID(
                vehicle_id
            ).lower()

            if "ambulance" in type_id:

                counts["ambulance"] += 1

            elif "motorcycle" in type_id:

                counts["motorcycle"] += 1

            elif "bus" in type_id:

                counts["bus"] += 1

            elif "truck" in type_id:

                counts["truck"] += 1

            else:

                counts["car"] += 1

    except:

        pass

    return counts


# ============================================================
# INFORMATION PANEL
# ============================================================

def draw_information_panel():

    counts = get_vehicle_counts()

    panel = pygame.Rect(
        20,
        20,
        300,
        205
    )

    pygame.draw.rect(
        screen,
        (20, 20, 20),
        panel,
        border_radius=10
    )

    pygame.draw.rect(
        screen,
        WHITE,
        panel,
        2,
        border_radius=10
    )

    # Title

    title = FONT_MEDIUM.render(
        "INTELLI-TRAFFIC",
        True,
        WHITE
    )

    screen.blit(
        title,
        (
            38,
            35
        )
    )

    # Separator

    pygame.draw.line(
        screen,
        GREY,
        (
            35,
            65
        ),
        (
            305,
            65
        ),
        1
    )

    # Counts

    lines = [

        (
            "Cars",
            counts["car"],
            BLUE
        ),

        (
            "Motorcycles",
            counts["motorcycle"],
            BLUE
        ),

        (
            "Buses",
            counts["bus"],
            ORANGE
        ),

        (
            "Trucks",
            counts["truck"],
            GREY
        ),

        (
            "Ambulances",
            counts["ambulance"],
            RED
        )

    ]

    y = 78

    for name, value, color in lines:

        pygame.draw.circle(
            screen,
            color,
            (
                43,
                y + 8
            ),
            5
        )

        text = FONT_SMALL.render(
            f"{name:<12}: {value}",
            True,
            WHITE
        )

        screen.blit(
            text,
            (
                57,
                y
            )
        )

        y += 25


# ============================================================
# SIMULATION TIME
# ============================================================

def draw_simulation_time():

    try:

        simulation_time = traci.simulation.getTime()

        text = FONT_MEDIUM.render(
            f"TIME: {simulation_time:.1f} s",
            True,
            WHITE
        )

        panel = pygame.Rect(
            WIDTH - 245,
            20,
            220,
            50
        )

        pygame.draw.rect(
            screen,
            (20, 20, 20),
            panel,
            border_radius=8
        )

        pygame.draw.rect(
            screen,
            WHITE,
            panel,
            2,
            border_radius=8
        )

        screen.blit(
            text,
            (
                WIDTH - 225,
                33
            )
        )

    except:

        pass


# ============================================================
# AMBULANCE DETECTION
# ============================================================

def get_ambulances():

    ambulance_ids = []

    try:

        for vehicle_id in traci.vehicle.getIDList():

            type_id = traci.vehicle.getTypeID(
                vehicle_id
            ).lower()

            if "ambulance" in type_id:

                ambulance_ids.append(
                    vehicle_id
                )

    except:

        pass

    return ambulance_ids


# ============================================================
# EMERGENCY STATUS
# ============================================================

def draw_emergency_status():

    ambulances = get_ambulances()

    if len(ambulances) == 0:

        return

    panel_width = 340

    panel = pygame.Rect(
        WIDTH // 2 - panel_width // 2,
        18,
        panel_width,
        50
    )

    pygame.draw.rect(
        screen,
        (100, 15, 15),
        panel,
        border_radius=10
    )

    pygame.draw.rect(
        screen,
        RED,
        panel,
        2,
        border_radius=10
    )

    text = FONT_MEDIUM.render(
        f"AMBULANCE DETECTED: {len(ambulances)}",
        True,
        WHITE
    )

    text_rect = text.get_rect(
        center=panel.center
    )

    screen.blit(
        text,
        text_rect
    )


# ============================================================
# DIRECTION LABELS
# ============================================================

def draw_direction_labels():

    labels = [

        (
            "NORTH",
            CENTER_X - 35,
            90
        ),

        (
            "SOUTH",
            CENTER_X - 35,
            HEIGHT - 110
        ),

        (
            "WEST",
            90,
            CENTER_Y - 10
        ),

        (
            "EAST",
            WIDTH - 150,
            CENTER_Y - 10
        )

    ]

    for text_value, x, y in labels:

        text = FONT_SMALL.render(
            text_value,
            True,
            WHITE
        )

        screen.blit(
            text,
            (
                x,
                y
            )
        )


# ============================================================
# SUMO START
# ============================================================

def start_sumo():

    if not os.path.exists(
        SUMO_CONFIG
    ):

        print()
        print("ERROR")
        print("----------------------------------------------")
        print("SUMO configuration file not found:")
        print(SUMO_CONFIG)
        print("----------------------------------------------")
        print()

        sys.exit(1)

    sumo_command = [

        SUMO_BINARY,

        "-c",
        SUMO_CONFIG,

        "--step-length",
        "0.1",

        "--start"

    ]

    print()
    print("==============================================")
    print("STARTING SUMO BACKEND")
    print("==============================================")
    print()

    print(
        "Configuration:",
        SUMO_CONFIG
    )

    print()

    try:

        traci.start(
            sumo_command
        )

    except Exception as error:

        print()
        print("ERROR STARTING SUMO")
        print("----------------------------------------------")
        print(error)
        print("----------------------------------------------")
        print()

        sys.exit(1)


# ============================================================
# MAIN LOOP
# ============================================================

def main():

    # Start SUMO

    start_sumo()

    running = True

    try:

        while running:

            # =================================================
            # PYGAME EVENTS
            # =================================================

            for event in pygame.event.get():

                if event.type == pygame.QUIT:

                    running = False

                elif event.type == pygame.KEYDOWN:

                    # ESC

                    if event.key == pygame.K_ESCAPE:

                        running = False

            # =================================================
            # SUMO STEP
            # =================================================

            try:

                traci.simulationStep()

            except traci.TraCIException:

                print(
                    "TraCI connection closed."
                )

                running = False

                continue

            # =================================================
            # DRAW BACKGROUND
            # =================================================

            draw_background()

            # =================================================
            # DRAW ROADS
            # =================================================

            draw_roads()

            draw_intersection()

            draw_road_borders()

            draw_lane_markings()

            draw_stop_lines()

            # =================================================
            # DRAW TRAFFIC SIGNALS
            # =================================================

            draw_signals()

            # =================================================
            # DRAW VEHICLES
            # =================================================

            try:

                vehicle_ids = traci.vehicle.getIDList()

                for vehicle_id in vehicle_ids:

                    draw_vehicle(
                        vehicle_id
                    )

            except traci.TraCIException:

                pass

            # =================================================
            # INFORMATION
            # =================================================

            draw_information_panel()

            draw_simulation_time()

            draw_emergency_status()

            draw_direction_labels()

            # =================================================
            # UPDATE DISPLAY
            # =================================================

            pygame.display.flip()

            # =================================================
            # FPS
            # =================================================

            clock.tick(FPS)

    except KeyboardInterrupt:

        print()
        print(
            "Simulation stopped by user."
        )

    finally:

        # =====================================================
        # CLOSE TRACI
        # =====================================================

        try:

            traci.close()

        except:

            pass

        # =====================================================
        # CLOSE PYGAME
        # =====================================================

        pygame.quit()

        print()
        print(
            "INTELLI-TRAFFIC GUI CLOSED."
        )


# ============================================================
# PROGRAM ENTRY
# ============================================================

if __name__ == "__main__":

    main()