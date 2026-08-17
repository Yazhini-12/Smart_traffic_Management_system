import cv2
import json
import os
from ultralytics import YOLO


# ============================================================
# CONFIGURATION
# ============================================================

MODEL_PATH = "yolo11n.pt"

VIDEO_SOURCE = 0
# 0 = webcam
#
# If you want a video later:
# VIDEO_SOURCE = "traffic.mp4"


OUTPUT_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "traffic_data.json"
)


# ============================================================
# VEHICLE CLASSES
# ============================================================

VEHICLE_CLASSES = {
    0: "person",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
}


# ============================================================
# LOAD MODEL
# ============================================================

print("=" * 70)
print("SMART TRAFFIC MANAGEMENT - YOLO")
print("=" * 70)

print("Loading YOLO model...")

model = YOLO(MODEL_PATH)

print("YOLO model loaded successfully.")


# ============================================================
# INITIAL DATA
# ============================================================

traffic_data = {
    "total": 0,

    "vehicles": {
        "car": 0,
        "motorcycle": 0,
        "bus": 0,
        "truck": 0,
        "ambulance": 0
    },

    "directions": {
        "NORTH": {
            "vehicles": 0,
            "car": 0,
            "motorcycle": 0,
            "bus": 0,
            "truck": 0,
            "ambulance": 0
        },

        "SOUTH": {
            "vehicles": 0,
            "car": 0,
            "motorcycle": 0,
            "bus": 0,
            "truck": 0,
            "ambulance": 0
        },

        "EAST": {
            "vehicles": 0,
            "car": 0,
            "motorcycle": 0,
            "bus": 0,
            "truck": 0,
            "ambulance": 0
        },

        "WEST": {
            "vehicles": 0,
            "car": 0,
            "motorcycle": 0,
            "bus": 0,
            "truck": 0,
            "ambulance": 0
        }
    }
}


# ============================================================
# DETERMINE DIRECTION
# ============================================================

def get_direction(x, y, frame_width, frame_height):

    center_x = frame_width / 2
    center_y = frame_height / 2

    dx = x - center_x
    dy = y - center_y

    # Determine which side of the intersection
    # the detected vehicle is coming from.

    if abs(dx) > abs(dy):

        if dx < 0:
            return "WEST"

        return "EAST"

    else:

        if dy < 0:
            return "NORTH"

        return "SOUTH"


# ============================================================
# RESET DATA
# ============================================================

def reset_data():

    global traffic_data

    traffic_data = {
        "total": 0,

        "vehicles": {
            "car": 0,
            "motorcycle": 0,
            "bus": 0,
            "truck": 0,
            "ambulance": 0
        },

        "directions": {}
    }

    for direction in [
        "NORTH",
        "SOUTH",
        "EAST",
        "WEST"
    ]:

        traffic_data["directions"][direction] = {
            "vehicles": 0,
            "car": 0,
            "motorcycle": 0,
            "bus": 0,
            "truck": 0,
            "ambulance": 0
        }


# ============================================================
# SAVE DATA
# ============================================================

def save_data():

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            traffic_data,
            file,
            indent=4
        )


# ============================================================
# PRINT STATUS
# ============================================================

def print_status():

    print("\033[H\033[J", end="")

    print("=" * 80)
    print("SMART TRAFFIC MANAGEMENT SYSTEM")
    print("YOLO LIVE TRAFFIC DETECTION")
    print("=" * 80)

    print()

    print(
        f"TOTAL VEHICLES : "
        f"{traffic_data['total']}"
    )

    print()

    print("VEHICLE TYPES")
    print("-" * 80)

    for vehicle_type, count in traffic_data["vehicles"].items():

        print(
            f"{vehicle_type:<15} : {count}"
        )

    print()

    print("DIRECTION")
    print("-" * 80)

    for direction in [
        "NORTH",
        "SOUTH",
        "EAST",
        "WEST"
    ]:

        data = traffic_data["directions"][direction]

        print(
            f"{direction:<8} "
            f"vehicles={data['vehicles']:<3} "
            f"car={data['car']:<3} "
            f"bike={data['motorcycle']:<3} "
            f"bus={data['bus']:<3} "
            f"truck={data['truck']:<3} "
            f"ambulance={data['ambulance']}"
        )

    print("=" * 80)


# ============================================================
# MAIN
# ============================================================

def main():

    global traffic_data

    cap = cv2.VideoCapture(
        VIDEO_SOURCE
    )

    if not cap.isOpened():

        print()
        print("ERROR: Could not open camera/video.")
        print()
        print("If using webcam:")
        print("VIDEO_SOURCE = 0")
        print()
        print("If using video:")
        print('VIDEO_SOURCE = "traffic.mp4"')

        return


    print()
    print("Camera/video started.")
    print()
    print("Press Q to quit.")
    print()


    while True:

        ret, frame = cap.read()

        if not ret:

            print(
                "Video ended or frame could not be read."
            )

            break


        height, width = frame.shape[:2]


        # ====================================================
        # YOLO DETECTION
        # ====================================================

        results = model.track(
            frame,
            persist=True,
            verbose=False
        )


        # Reset current frame statistics

        reset_data()


        # ====================================================
        # PROCESS DETECTIONS
        # ====================================================

        for result in results:

            boxes = result.boxes

            if boxes is None:
                continue


            for box in boxes:

                cls_id = int(
                    box.cls[0]
                )

                confidence = float(
                    box.conf[0]
                )


                if confidence < 0.40:
                    continue


                if cls_id not in VEHICLE_CLASSES:
                    continue


                vehicle_class = VEHICLE_CLASSES[
                    cls_id
                ]


                # Ignore person

                if vehicle_class == "person":
                    continue


                # Bounding box

                x1, y1, x2, y2 = map(
                    int,
                    box.xyxy[0]
                )


                center_x = int(
                    (x1 + x2) / 2
                )

                center_y = int(
                    (y1 + y2) / 2
                )


                # =================================================
                # DIRECTION
                # =================================================

                direction = get_direction(
                    center_x,
                    center_y,
                    width,
                    height
                )


                # =================================================
                # UPDATE GLOBAL COUNT
                # =================================================

                traffic_data["total"] += 1


                traffic_data[
                    "vehicles"
                ][vehicle_class] += 1


                traffic_data[
                    "directions"
                ][direction]["vehicles"] += 1


                traffic_data[
                    "directions"
                ][direction][vehicle_class] += 1


                # =================================================
                # DRAW DETECTION
                # =================================================

                label = (
                    f"{vehicle_class} "
                    f"{confidence:.2f}"
                )


                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )


                cv2.putText(
                    frame,
                    label,
                    (x1, max(y1 - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2
                )


                cv2.circle(
                    frame,
                    (center_x, center_y),
                    4,
                    (0, 0, 255),
                    -1
                )


        # ========================================================
        # DRAW DIRECTION ZONES
        # ========================================================

        cv2.line(
            frame,
            (width // 2, 0),
            (width // 2, height),
            (255, 255, 255),
            1
        )

        cv2.line(
            frame,
            (0, height // 2),
            (width, height // 2),
            (255, 255, 255),
            1
        )


        # ========================================================
        # DISPLAY TRAFFIC DATA
        # ========================================================

        y = 30

        cv2.putText(
            frame,
            f"TOTAL: {traffic_data['total']}",
            (10, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 255),
            2
        )


        y += 35


        for direction in [
            "NORTH",
            "SOUTH",
            "EAST",
            "WEST"
        ]:

            count = (
                traffic_data[
                    "directions"
                ][direction]["vehicles"]
            )

            cv2.putText(
                frame,
                f"{direction}: {count}",
                (10, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2
            )

            y += 30


        # ========================================================
        # SAVE JSON
        # ========================================================

        save_data()


        # ========================================================
        # PRINT TERMINAL
        # ========================================================

        print_status()


        # ========================================================
        # SHOW WINDOW
        # ========================================================

        cv2.imshow(
            "INTELLI-TRAFFIC - YOLO",
            frame
        )


        # ========================================================
        # EXIT
        # ========================================================

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):

            break


    cap.release()

    cv2.destroyAllWindows()


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    main()