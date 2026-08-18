
import os
import sys
import math
import time
import shutil

# ============================================================
# SUMO SETUP
# ============================================================

if "SUMO_HOME" in os.environ:
    sys.path.append(os.path.join(os.environ["SUMO_HOME"], "tools"))

import traci

# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

SUMO_DIR = os.path.join(PROJECT_DIR, "sumo")

SUMO_CONFIG = os.path.join(
    SUMO_DIR,
    "simulation.sumocfg"
)

DATASET_DIR = os.path.join(
    PROJECT_DIR,
    "dataset",
    "yolo_dataset"
)

IMAGE_DIR = os.path.join(
    DATASET_DIR,
    "images"
)

LABEL_DIR = os.path.join(
    DATASET_DIR,
    "labels"
)

PREVIEW_DIR = os.path.join(
    DATASET_DIR,
    "preview"
)

CLASSES_FILE = os.path.join(
    DATASET_DIR,
    "classes.txt"
)

YAML_FILE = os.path.join(
    DATASET_DIR,
    "data.yaml"
)

# ============================================================
# SUMO BINARY
# ============================================================

SUMO_BINARY = "sumo-gui"

# ============================================================
# SCREENSHOT SETTINGS
# ============================================================

IMAGE_WIDTH = 1356
IMAGE_HEIGHT = 519

VIEW_ID = "View #0"

# Number of training images to generate
NUM_FRAMES = 200

# ============================================================
# YOLO CLASSES
# ============================================================

CLASS_NAMES = [
    "car",
    "motorcycle",
    "bus",
    "truck",
    "ambulance"
]

CLASS_IDS = {
    "car": 0,
    "motorcycle": 1,
    "bus": 2,
    "truck": 3,
    "ambulance": 4
}

# ============================================================
# VEHICLE TYPE -> YOLO CLASS
# ============================================================

def get_vehicle_class(veh_id):

    try:
        type_id = traci.vehicle.getTypeID(veh_id).lower()
        shape = traci.vehicle.getShapeClass(veh_id).lower()

        combined = type_id + " " + shape + " " + veh_id.lower()

        # Ambulance first
        if "ambulance" in combined:
            return "ambulance"

        if "motorcycle" in combined:
            return "motorcycle"

        if "bike" in combined:
            return "motorcycle"

        if "bus" in combined:
            return "bus"

        if "truck" in combined:
            return "truck"

        return "car"

    except Exception:
        return "car"


# ============================================================
# CREATE DIRECTORIES
# ============================================================

def prepare_directories():

    os.makedirs(DATASET_DIR, exist_ok=True)
    os.makedirs(IMAGE_DIR, exist_ok=True)
    os.makedirs(LABEL_DIR, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)

    # Remove old generated data
    for folder in [IMAGE_DIR, LABEL_DIR, PREVIEW_DIR]:

        for name in os.listdir(folder):

            path = os.path.join(folder, name)

            try:

                if os.path.isfile(path):
                    os.remove(path)

                elif os.path.isdir(path):
                    shutil.rmtree(path)

            except Exception as e:
                print("Could not remove:", path, e)

    # classes.txt
    with open(CLASSES_FILE, "w", encoding="utf-8") as f:

        for name in CLASS_NAMES:
            f.write(name + "\n")

    # data.yaml
    with open(YAML_FILE, "w", encoding="utf-8") as f:

        f.write(
            f"path: {DATASET_DIR.replace(chr(92), '/')}\n"
        )

        f.write("train: images\n")
        f.write("val: images\n\n")

        f.write("names:\n")

        for i, name in enumerate(CLASS_NAMES):
            f.write(f"  {i}: {name}\n")


# ============================================================
# WORLD -> IMAGE COORDINATES
# ============================================================

def world_to_pixel(x, y, boundary):

    (xmin, ymin), (xmax, ymax) = boundary

    world_width = xmax - xmin
    world_height = ymax - ymin

    if world_width <= 0 or world_height <= 0:
        return None

    px = ((x - xmin) / world_width) * IMAGE_WIDTH

    # SUMO Y grows upward.
    # Image Y grows downward.
    py = IMAGE_HEIGHT - (
        ((y - ymin) / world_height) * IMAGE_HEIGHT
    )

    return px, py


# ============================================================
# VEHICLE BOUNDING BOX
# ============================================================

def vehicle_bbox(veh_id, boundary):

    try:

        x, y = traci.vehicle.getPosition(veh_id)

        length = traci.vehicle.getLength(veh_id)
        width = traci.vehicle.getWidth(veh_id)

        angle = traci.vehicle.getAngle(veh_id)

        if length <= 0:
            length = 5.0

        if width <= 0:
            width = 2.0

        # ----------------------------------------------------
        # Vehicle rectangle corners in SUMO world coordinates
        # ----------------------------------------------------

        half_length = length / 2.0
        half_width = width / 2.0

        # SUMO vehicle angle:
        # 0 degrees = north
        # 90 degrees = east
        #
        # Convert to mathematical angle.
        theta = math.radians(90.0 - angle)

        cos_t = math.cos(theta)
        sin_t = math.sin(theta)

        corners = []

        for forward, lateral in [
            (half_length, half_width),
            (half_length, -half_width),
            (-half_length, -half_width),
            (-half_length, half_width)
        ]:

            dx = forward * cos_t - lateral * sin_t
            dy = forward * sin_t + lateral * cos_t

            corners.append(
                (x + dx, y + dy)
            )

        # ----------------------------------------------------
        # Convert corners to pixels
        # ----------------------------------------------------

        pixels = []

        for wx, wy in corners:

            result = world_to_pixel(
                wx,
                wy,
                boundary
            )

            if result is not None:
                pixels.append(result)

        if not pixels:
            return None

        xs = [p[0] for p in pixels]
        ys = [p[1] for p in pixels]

        xmin = min(xs)
        xmax = max(xs)
        ymin = min(ys)
        ymax = max(ys)

        # ----------------------------------------------------
        # Small safety padding
        # ----------------------------------------------------

        padding = 2

        xmin -= padding
        ymin -= padding
        xmax += padding
        ymax += padding

        # Clip to image
        xmin = max(0, min(IMAGE_WIDTH - 1, xmin))
        xmax = max(0, min(IMAGE_WIDTH - 1, xmax))

        ymin = max(0, min(IMAGE_HEIGHT - 1, ymin))
        ymax = max(0, min(IMAGE_HEIGHT - 1, ymax))

        if xmax <= xmin or ymax <= ymin:
            return None

        return xmin, ymin, xmax, ymax

    except Exception:
        return None


# ============================================================
# YOLO LABEL
# ============================================================

def make_yolo_line(class_id, bbox):

    xmin, ymin, xmax, ymax = bbox

    center_x = (xmin + xmax) / 2.0
    center_y = (ymin + ymax) / 2.0

    width = xmax - xmin
    height = ymax - ymin

    # Normalize
    center_x /= IMAGE_WIDTH
    center_y /= IMAGE_HEIGHT

    width /= IMAGE_WIDTH
    height /= IMAGE_HEIGHT

    # Clamp
    center_x = max(0.0, min(1.0, center_x))
    center_y = max(0.0, min(1.0, center_y))

    width = max(0.0, min(1.0, width))
    height = max(0.0, min(1.0, height))

    return (
        f"{class_id} "
        f"{center_x:.6f} "
        f"{center_y:.6f} "
        f"{width:.6f} "
        f"{height:.6f}"
    )


# ============================================================
# CREATE PREVIEW
# ============================================================

def create_preview(image_path, label_path, output_path):

    try:

        from PIL import Image, ImageDraw, ImageFont

        image = Image.open(image_path).convert("RGB")

        draw = ImageDraw.Draw(image)

        if not os.path.exists(label_path):

            image.save(output_path)

            return

        with open(label_path, "r") as f:

            lines = f.readlines()

        for line in lines:

            parts = line.strip().split()

            if len(parts) != 5:
                continue

            class_id = int(parts[0])

            cx = float(parts[1])
            cy = float(parts[2])
            w = float(parts[3])
            h = float(parts[4])

            x1 = int((cx - w / 2) * IMAGE_WIDTH)
            y1 = int((cy - h / 2) * IMAGE_HEIGHT)

            x2 = int((cx + w / 2) * IMAGE_WIDTH)
            y2 = int((cy + h / 2) * IMAGE_HEIGHT)

            x1 = max(0, min(IMAGE_WIDTH - 1, x1))
            y1 = max(0, min(IMAGE_HEIGHT - 1, y1))
            x2 = max(0, min(IMAGE_WIDTH - 1, x2))
            y2 = max(0, min(IMAGE_HEIGHT - 1, y2))

            name = CLASS_NAMES[class_id]

            draw.rectangle(
                [x1, y1, x2, y2],
                outline=(255, 0, 0),
                width=2
            )

            draw.text(
                (x1, max(0, y1 - 15)),
                name,
                fill=(255, 0, 0)
            )

        image.save(output_path)

    except Exception as e:

        print("Preview error:", e)


# ============================================================
# CHECK SUMO GUI
# ============================================================

def find_view():

    try:

        views = traci.gui.getIDList()

        print("SUMO GUI views:", views)

        if VIEW_ID in views:
            return VIEW_ID

        if len(views) > 0:
            return views[0]

        return None

    except Exception as e:

        print("Could not read SUMO GUI views:", e)

        return None


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 70)
    print("INTELLI-TRAFFIC")
    print("SUMO -> YOLO GROUND TRUTH DATASET GENERATOR")
    print("=" * 70)

    print()
    print("Project:")
    print(PROJECT_DIR)

    print()
    print("SUMO configuration:")
    print(SUMO_CONFIG)

    print()
    print("Dataset:")
    print(DATASET_DIR)

    # --------------------------------------------------------
    # Check configuration
    # --------------------------------------------------------

    if not os.path.exists(SUMO_CONFIG):

        print()
        print("ERROR: SUMO configuration not found:")
        print(SUMO_CONFIG)
        return

    # --------------------------------------------------------
    # Prepare dataset
    # --------------------------------------------------------

    prepare_directories()

    print()
    print("Dataset folders prepared.")

    # --------------------------------------------------------
    # Start SUMO-GUI
    # --------------------------------------------------------

    print()
    print("Starting SUMO-GUI...")

    sumo_cmd = [
        SUMO_BINARY,
        "-c",
        SUMO_CONFIG,
        "--start"
    ]

    try:

        traci.start(sumo_cmd)

    except Exception as e:

        print()
        print("ERROR starting SUMO:")
        print(e)

        return

    try:

        # ----------------------------------------------------
        # Wait for GUI
        # ----------------------------------------------------

        view_id = None

        for _ in range(20):

            try:

                views = traci.gui.getIDList()

                if views:

                    view_id = (
                        VIEW_ID
                        if VIEW_ID in views
                        else views[0]
                    )

                    break

            except Exception:
                pass

            time.sleep(0.2)

        if view_id is None:

            print()
            print("ERROR: SUMO GUI view was not found.")
            print("Available views could not be detected.")

            return

        print()
        print("Using SUMO view:", view_id)

        # ----------------------------------------------------
        # Set screenshot size
        # ----------------------------------------------------

        try:

            traci.gui.setSchema(
                view_id,
                "real world"
            )

        except Exception:
            pass

        # ----------------------------------------------------
        # Get network boundary
        # ----------------------------------------------------

        net_boundary = traci.simulation.getNetBoundary()

        print()
        print("Network boundary:")
        print(net_boundary)

        # ----------------------------------------------------
        # Set GUI boundary
        # ----------------------------------------------------

        try:

            (xmin, ymin), (xmax, ymax) = net_boundary

            # Add a small margin
            margin_x = max(
                10.0,
                (xmax - xmin) * 0.05
            )

            margin_y = max(
                10.0,
                (ymax - ymin) * 0.05
            )

            traci.gui.setBoundary(
                view_id,
                xmin - margin_x,
                ymin - margin_y,
                xmax + margin_x,
                ymax + margin_y
            )

        except Exception as e:

            print(
                "Could not set GUI boundary:",
                e
            )

        # ----------------------------------------------------
        # IMPORTANT
        # ----------------------------------------------------
        # screenshot() happens at the NEXT simulationStep.
        # Therefore:
        #
        # 1. Advance SUMO
        # 2. Request screenshot
        # 3. Advance SUMO again
        # 4. Read vehicle positions
        #
        # This fixes "Screenshot was not created".
        # ----------------------------------------------------

        total_boxes = 0

        class_counts = {
            "car": 0,
            "motorcycle": 0,
            "bus": 0,
            "truck": 0,
            "ambulance": 0
        }

        generated_images = 0

        for frame in range(1, NUM_FRAMES + 1):

            print()
            print("-" * 70)

            # ------------------------------------------------
            # STEP 1
            # ------------------------------------------------

            traci.simulationStep()

            # ------------------------------------------------
            # Screenshot filename
            # ------------------------------------------------

            image_name = f"sumo_{frame:04d}.png"

            image_path = os.path.join(
                IMAGE_DIR,
                image_name
            )

            label_name = (
                f"sumo_{frame:04d}.txt"
            )

            label_path = os.path.join(
                LABEL_DIR,
                label_name
            )

            preview_path = os.path.join(
                PREVIEW_DIR,
                image_name
            )

            # ------------------------------------------------
            # Ask SUMO for screenshot
            # ------------------------------------------------

            try:

                traci.gui.screenshot(
                    view_id,
                    image_path,
                    IMAGE_WIDTH,
                    IMAGE_HEIGHT
                )

            except Exception as e:

                print(
                    "Screenshot request failed:",
                    e
                )

                continue

            # ------------------------------------------------
            # STEP 2
            #
            # Screenshot is actually created here.
            # ------------------------------------------------

            traci.simulationStep()

            # ------------------------------------------------
            # Check screenshot
            # ------------------------------------------------

            if not os.path.exists(image_path):

                print(
                    "ERROR: Screenshot still not created."
                )

                continue

            file_size = os.path.getsize(
                image_path
            )

            if file_size < 100:

                print(
                    "ERROR: Screenshot file is empty."
                )

                continue

            generated_images += 1

            # ------------------------------------------------
            # Get current vehicles
            # ------------------------------------------------

            vehicle_ids = (
                traci.vehicle.getIDList()
            )

            print(
                f"Frame {frame}/{NUM_FRAMES}"
            )

            print(
                "Screenshot:",
                image_name
            )

            print(
                "Vehicles:",
                len(vehicle_ids)
            )

            # ------------------------------------------------
            # IMPORTANT:
            # Boundary must match the screenshot.
            # ------------------------------------------------

            try:

                boundary = traci.gui.getBoundary(
                    view_id
                )

            except Exception:

                boundary = net_boundary

            # ------------------------------------------------
            # Generate labels
            # ------------------------------------------------

            label_lines = []

            frame_boxes = 0

            for veh_id in vehicle_ids:

                vehicle_class = get_vehicle_class(
                    veh_id
                )

                bbox = vehicle_bbox(
                    veh_id,
                    boundary
                )

                if bbox is None:
                    continue

                class_id = CLASS_IDS[
                    vehicle_class
                ]

                yolo_line = make_yolo_line(
                    class_id,
                    bbox
                )

                label_lines.append(
                    yolo_line
                )

                frame_boxes += 1

                total_boxes += 1

                class_counts[
                    vehicle_class
                ] += 1

            # ------------------------------------------------
            # Write YOLO label file
            # ------------------------------------------------

            with open(
                label_path,
                "w",
                encoding="utf-8"
            ) as f:

                for line in label_lines:
                    f.write(line + "\n")

            # ------------------------------------------------
            # Preview
            # ------------------------------------------------

            create_preview(
                image_path,
                label_path,
                preview_path
            )

            print(
                "YOLO boxes:",
                frame_boxes
            )

            print(
                "Preview:",
                preview_path
            )

        # ----------------------------------------------------
        # RESULTS
        # ----------------------------------------------------

        print()
        print("=" * 70)
        print("DATASET GENERATION COMPLETE")
        print("=" * 70)

        print()
        print(
            "Images generated:",
            generated_images
        )

        print(
            "Total YOLO boxes:",
            total_boxes
        )

        print()
        print("Vehicle classes:")

        for name in CLASS_NAMES:

            print(
                f"  {name:<12}: "
                f"{class_counts[name]}"
            )

        print()
        print("Images:")
        print(IMAGE_DIR)

        print()
        print("Labels:")
        print(LABEL_DIR)

        print()
        print("Preview:")
        print(PREVIEW_DIR)

        print()
        print("Classes:")
        print(CLASSES_FILE)

        print()
        print("YAML:")
        print(YAML_FILE)

        # ----------------------------------------------------
        # Important final check
        # ----------------------------------------------------

        if total_boxes == 0:

            print()
            print("=" * 70)
            print("ERROR: ZERO YOLO BOXES")
            print("=" * 70)

            print()
            print(
                "SUMO contains vehicles, so the problem "
                "is probably the world-to-image mapping."
            )

            print()
            print(
                "Check the PREVIEW folder."
            )

        else:

            print()
            print("=" * 70)
            print("SUCCESS")
            print("=" * 70)

            print()
            print(
                "Vehicles were converted into YOLO labels."
            )

            print()
            print(
                "Open this folder:"
            )

            print(PREVIEW_DIR)

            print()
            print(
                "The red boxes should appear around "
                "the SUMO vehicles."
            )

    finally:

        try:
            traci.close()
        except Exception:
            pass


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    main()
