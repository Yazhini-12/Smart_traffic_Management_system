import os
import sys
import time
import cv2
import traci

from ultralytics import YOLO


# ============================================================
# PROJECT PATH
# ============================================================

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)


# ============================================================
# SUMO CONFIGURATION
# ============================================================

SUMO_CONFIG = os.path.join(
    PROJECT_ROOT,
    "sumo",
    "simulation.sumocfg"
)

SUMO_BINARY = "sumo-gui"


# ============================================================
# YOLO MODEL
# ============================================================

MODEL_PATH = "yolo11n.pt"

model = YOLO(MODEL_PATH)


# ============================================================
# OUTPUT
# ============================================================

OUTPUT_DIR = os.path.join(
    PROJECT_ROOT,
    "yolo",
    "frames"
)

os.makedirs(
    OUTPUT_DIR,
    exist_ok=True
)


# ============================================================
# VEHICLE CLASSES
# COCO DATASET
# ============================================================

VEHICLE_CLASSES = {
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck"
}


# ============================================================
# START SUMO
# ============================================================

def start_sumo():

    sumo_cmd = [

        SUMO_BINARY,

        "-c",
        SUMO_CONFIG,

        "--start",

        "--delay",
        "100"

    ]

    print()
    print("=" * 70)
    print("STARTING SUMO")
    print("=" * 70)

    traci.start(
        sumo_cmd
    )

    print("SUMO connected.")
    print()


# ============================================================
# TAKE SUMO SCREENSHOT
# ============================================================

def capture_sumo():

    filename = os.path.join(
        OUTPUT_DIR,
        "sumo_frame.png"
    )

    try:

        traci.gui.screenshot(
            "View #0",
            filename
        )

        return filename

    except Exception as e:

        print(
            "Screenshot error:",
            repr(e)
        )

        return None


# ============================================================
# YOLO DETECTION
# ============================================================

def detect_vehicles(image_path):

    frame = cv2.imread(
        image_path
    )

    if frame is None:

        print(
            "Could not read SUMO screenshot."
        )

        return None, {}

    results = model(
        frame,
        verbose=False
    )

    counts = {
        "car": 0,
        "motorcycle": 0,
        "bus": 0,
        "truck": 0
    }

    annotated = frame.copy()

    for result in results:

        boxes = result.boxes

        for box in boxes:

            class_id = int(
                box.cls[0]
            )

            confidence = float(
                box.conf[0]
            )

            if class_id not in VEHICLE_CLASSES:
                continue

            if confidence < 0.35:
                continue

            vehicle_type = VEHICLE_CLASSES[
                class_id
            ]

            counts[
                vehicle_type
            ] += 1

            x1, y1, x2, y2 = map(
                int,
                box.xyxy[0]
            )

            label = (
                f"{vehicle_type} "
                f"{confidence:.2f}"
            )

            cv2.rectangle(
                annotated,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2
            )

            cv2.putText(
                annotated,
                label,
                (x1, y1 - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

    return annotated, counts


# ============================================================
# DRAW DASHBOARD
# ============================================================

def draw_dashboard(
    frame,
    counts,
    simulation_time
):

    total = sum(
        counts.values()
    )

    height, width = frame.shape[:2]

    # --------------------------------------------------------
    # DARK DASHBOARD AREA
    # --------------------------------------------------------

    overlay = frame.copy()

    cv2.rectangle(
        overlay,
        (0, 0),
        (360, 185),
        (0, 0, 0),
        -1
    )

    frame = cv2.addWeighted(
        overlay,
        0.70,
        frame,
        0.30,
        0
    )

    # --------------------------------------------------------
    # TITLE
    # --------------------------------------------------------

    cv2.putText(
        frame,
        "INTELLI-TRAFFIC - YOLO",
        (15, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.75,
        (0, 255, 255),
        2
    )

    # --------------------------------------------------------
    # TOTAL
    # --------------------------------------------------------

    cv2.putText(
        frame,
        f"TOTAL VEHICLES: {total}",
        (15, 65),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2
    )

    # --------------------------------------------------------
    # VEHICLE TYPES
    # --------------------------------------------------------

    cv2.putText(
        frame,
        f"CAR        : {counts['car']}",
        (15, 95),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2
    )

    cv2.putText(
        frame,
        f"MOTORCYCLE : {counts['motorcycle']}",
        (15, 120),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2
    )

    cv2.putText(
        frame,
        f"BUS        : {counts['bus']}",
        (15, 145),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2
    )

    cv2.putText(
        frame,
        f"TRUCK      : {counts['truck']}",
        (15, 170),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2
    )

    # --------------------------------------------------------
    # SUMO TIME
    # --------------------------------------------------------

    cv2.putText(
        frame,
        f"SUMO TIME: {simulation_time:.1f}s",
        (width - 230, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        2
    )

    return frame


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 70)
    print("INTELLI-TRAFFIC")
    print("SUMO + YOLO VEHICLE DETECTION")
    print("=" * 70)

    start_sumo()

    try:

        while (
            traci.simulation.getTime()
            < 1000
        ):

            # ------------------------------------------------
            # ADVANCE SUMO
            # ------------------------------------------------

            traci.simulationStep()

            simulation_time = (
                traci.simulation.getTime()
            )

            # ------------------------------------------------
            # SCREENSHOT
            # ------------------------------------------------

            image_path = capture_sumo()

            if image_path is None:
                continue

            # ------------------------------------------------
            # YOLO
            # ------------------------------------------------

            frame, counts = detect_vehicles(
                image_path
            )

            if frame is None:
                continue

            # ------------------------------------------------
            # DASHBOARD
            # ------------------------------------------------

            frame = draw_dashboard(
                frame,
                counts,
                simulation_time
            )

            # ------------------------------------------------
            # DISPLAY
            # ------------------------------------------------

            cv2.imshow(
                "INTELLI-TRAFFIC - SUMO YOLO",
                frame
            )

            # ------------------------------------------------
            # PRINT DATA
            # ------------------------------------------------

            total = sum(
                counts.values()
            )

            print(
                f"TIME={simulation_time:6.1f} | "
                f"TOTAL={total:3d} | "
                f"CAR={counts['car']:3d} | "
                f"MOTO={counts['motorcycle']:3d} | "
                f"BUS={counts['bus']:3d} | "
                f"TRUCK={counts['truck']:3d}"
            )

            # ------------------------------------------------
            # ESC
            # ------------------------------------------------

            key = cv2.waitKey(1)

            if key == 27:
                break

    except KeyboardInterrupt:

        print(
            "\nStopped by user."
        )

    except Exception as e:

        print()
        print(
            "ERROR:"
        )
        print(
            repr(e)
        )

    finally:

        cv2.destroyAllWindows()

        try:
            traci.close()
        except:
            pass

        print()
        print("=" * 70)
        print("SUMO + YOLO CLOSED")
        print("=" * 70)


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    main()