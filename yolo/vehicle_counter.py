import os
import cv2
import json
import csv
from datetime import datetime
from ultralytics import YOLO


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATH = os.path.join(BASE_DIR, "yolo11n.pt")

OUTPUT_JSON = os.path.join(BASE_DIR, "traffic_data.json")
OUTPUT_CSV = os.path.join(BASE_DIR, "results.csv")

CONFIDENCE = 0.35

# Vehicles we want
VEHICLE_CLASSES = {
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck"
}


# ============================================================
# LOAD MODEL
# ============================================================

print("=" * 70)
print("INTELLI-TRAFFIC")
print("YOLO VEHICLE COUNTER")
print("=" * 70)

print("\nLoading YOLO model...")

model = YOLO(MODEL_PATH)

print("YOLO model loaded successfully.")


# ============================================================
# DETERMINE ROAD DIRECTION
# ============================================================

def get_direction(cx, cy, width, height):

    center_x = width / 2
    center_y = height / 2

    dx = cx - center_x
    dy = cy - center_y

    # Decide based on which axis the vehicle is farther from
    if abs(dx) > abs(dy):

        if dx < 0:
            return "WEST"
        else:
            return "EAST"

    else:

        if dy < 0:
            return "NORTH"
        else:
            return "SOUTH"


# ============================================================
# PROCESS IMAGE
# ============================================================

def process_image(image_path, output_path=None):

    print("\n" + "=" * 70)
    print("PROCESSING IMAGE")
    print("=" * 70)

    print("Image:", image_path)

    image = cv2.imread(image_path)

    if image is None:
        print("ERROR: Could not read image.")
        return None

    height, width = image.shape[:2]

    print("Image size:", width, "x", height)

    # --------------------------------------------------------
    # YOLO DETECTION
    # --------------------------------------------------------

    results = model(
        image,
        conf=CONFIDENCE,
        verbose=False
    )

    # --------------------------------------------------------
    # COUNTERS
    # --------------------------------------------------------

    total = 0

    type_count = {
        "car": 0,
        "motorcycle": 0,
        "bus": 0,
        "truck": 0
    }

    direction_count = {
        "NORTH": 0,
        "SOUTH": 0,
        "EAST": 0,
        "WEST": 0
    }

    direction_type_count = {

        "NORTH": {
            "car": 0,
            "motorcycle": 0,
            "bus": 0,
            "truck": 0
        },

        "SOUTH": {
            "car": 0,
            "motorcycle": 0,
            "bus": 0,
            "truck": 0
        },

        "EAST": {
            "car": 0,
            "motorcycle": 0,
            "bus": 0,
            "truck": 0
        },

        "WEST": {
            "car": 0,
            "motorcycle": 0,
            "bus": 0,
            "truck": 0
        }
    }

    detections = []

    # --------------------------------------------------------
    # READ DETECTIONS
    # --------------------------------------------------------

    for result in results:

        if result.boxes is None:
            continue

        for box in result.boxes:

            cls_id = int(box.cls[0])

            confidence = float(box.conf[0])

            if cls_id not in VEHICLE_CLASSES:
                continue

            vehicle_type = VEHICLE_CLASSES[cls_id]

            x1, y1, x2, y2 = box.xyxy[0].tolist()

            x1 = int(x1)
            y1 = int(y1)
            x2 = int(x2)
            y2 = int(y2)

            # Center point
            cx = int((x1 + x2) / 2)
            cy = int((y1 + y2) / 2)

            direction = get_direction(
                cx,
                cy,
                width,
                height
            )

            # Counts
            total += 1

            type_count[vehicle_type] += 1

            direction_count[direction] += 1

            direction_type_count[
                direction
            ][vehicle_type] += 1

            detections.append({
                "type": vehicle_type,
                "confidence": round(confidence, 3),
                "direction": direction,
                "bbox": [
                    x1,
                    y1,
                    x2,
                    y2
                ]
            })

            # ------------------------------------------------
            # DRAW BOX
            # ------------------------------------------------

            cv2.rectangle(
                image,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2
            )

            label = (
                f"{vehicle_type} "
                f"{confidence:.2f} "
                f"{direction}"
            )

            cv2.putText(
                image,
                label,
                (x1, max(y1 - 8, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 0),
                2
            )

            # Center point
            cv2.circle(
                image,
                (cx, cy),
                4,
                (0, 0, 255),
                -1
            )

    # ========================================================
    # DRAW ROAD DIVISION
    # ========================================================

    center_x = width // 2
    center_y = height // 2

    cv2.line(
        image,
        (center_x, 0),
        (center_x, height),
        (255, 255, 255),
        1
    )

    cv2.line(
        image,
        (0, center_y),
        (width, center_y),
        (255, 255, 255),
        1
    )

    # ========================================================
    # DISPLAY INFORMATION
    # ========================================================

    cv2.putText(
        image,
        f"TOTAL: {total}",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.9,
        (0, 255, 255),
        2
    )

    y = 70

    for direction in [
        "NORTH",
        "SOUTH",
        "EAST",
        "WEST"
    ]:

        text = (
            f"{direction}: "
            f"{direction_count[direction]}"
        )

        cv2.putText(
            image,
            text,
            (20, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2
        )

        y += 30

    # ========================================================
    # SAVE RESULT IMAGE
    # ========================================================

    if output_path is None:

        filename = os.path.basename(image_path)

        name, ext = os.path.splitext(filename)

        output_path = os.path.join(
            BASE_DIR,
            "frames",
            name + "_detected.png"
        )

    os.makedirs(
        os.path.dirname(output_path),
        exist_ok=True
    )

    cv2.imwrite(
        output_path,
        image
    )

    print("\nDetection image saved:")
    print(output_path)

    # ========================================================
    # TRAFFIC DATA
    # ========================================================

    traffic_data = {

        "timestamp": datetime.now().isoformat(),

        "image": os.path.basename(image_path),

        "total_vehicles": total,

        "vehicle_types": type_count,

        "directions": direction_count,

        "direction_vehicle_types":
            direction_type_count,

        "detections": detections
    }

    # ========================================================
    # SAVE JSON
    # ========================================================

    with open(
        OUTPUT_JSON,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            traffic_data,
            f,
            indent=4
        )

    # ========================================================
    # SAVE CSV
    # ========================================================

    file_exists = os.path.exists(OUTPUT_CSV)

    with open(
        OUTPUT_CSV,
        "a",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.writer(f)

        if not file_exists:

            writer.writerow([
                "timestamp",
                "image",
                "total",
                "car",
                "motorcycle",
                "bus",
                "truck",
                "north",
                "south",
                "east",
                "west"
            ])

        writer.writerow([
            datetime.now().isoformat(),
            os.path.basename(image_path),
            total,
            type_count["car"],
            type_count["motorcycle"],
            type_count["bus"],
            type_count["truck"],
            direction_count["NORTH"],
            direction_count["SOUTH"],
            direction_count["EAST"],
            direction_count["WEST"]
        ])

    # ========================================================
    # PRINT RESULTS
    # ========================================================

    print("\n" + "=" * 70)
    print("TRAFFIC DETECTION RESULT")
    print("=" * 70)

    print(f"\nTOTAL VEHICLES : {total}")

    print("\nVEHICLE TYPES")
    print("-" * 70)

    for vehicle_type, count in type_count.items():

        print(
            f"{vehicle_type:<15}: {count}"
        )

    print("\nDIRECTION")
    print("-" * 70)

    for direction, count in direction_count.items():

        print(
            f"{direction:<15}: {count}"
        )

    print("\n" + "=" * 70)

    return traffic_data


# ============================================================
# PROCESS ALL TRAFFIC IMAGES
# ============================================================

def process_all_images():

    images = []

    for filename in os.listdir(BASE_DIR):

        if filename.lower().endswith(
            (".png", ".jpg", ".jpeg")
        ):

            if (
                filename.startswith("traffic_img")
            ):

                images.append(filename)

    images.sort()

    if not images:

        print(
            "\nNo traffic images found."
        )

        return

    print(
        f"\nFound {len(images)} traffic images."
    )

    for filename in images:

        image_path = os.path.join(
            BASE_DIR,
            filename
        )

        output_path = os.path.join(
            BASE_DIR,
            "frames",
            filename.replace(
                ".png",
                "_detected.png"
            )
        )

        process_image(
            image_path,
            output_path
        )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    process_all_images()