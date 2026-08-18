from pathlib import Path
import shutil

from PIL import Image, ImageDraw
from sahi import AutoDetectionModel
from sahi.predict import get_sliced_prediction


# ============================================================
# INTELLI-TRAFFIC
# SUMO SMALL VEHICLE AUTO-LABELER
# YOLO + SAHI SLICED DETECTION
# ============================================================


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

INPUT_DIR = BASE_DIR / "dataset" / "raw_images"

OUTPUT_DIR = BASE_DIR / "dataset" / "yolo_dataset"

IMAGE_DIR = OUTPUT_DIR / "images"
LABEL_DIR = OUTPUT_DIR / "labels"
PREVIEW_DIR = OUTPUT_DIR / "preview"

MODEL_PATH = BASE_DIR / "yolo11n.pt"


# ============================================================
# SETTINGS
# ============================================================

# LOWER confidence because SUMO vehicles are tiny
CONFIDENCE = 0.08

# Slice size
SLICE_HEIGHT = 512
SLICE_WIDTH = 512

# Overlap between slices
OVERLAP_HEIGHT = 0.25
OVERLAP_WIDTH = 0.25


# ============================================================
# COCO VEHICLE CLASSES
# ============================================================

# COCO IDs:
#
# 2 = car
# 3 = motorcycle
# 5 = bus
# 7 = truck

VEHICLE_CLASSES = {
    2: 0,
    3: 1,
    5: 2,
    7: 3
}

CLASS_NAMES = [
    "car",
    "motorcycle",
    "bus",
    "truck"
]


# ============================================================
# CREATE DIRECTORIES
# ============================================================

INPUT_DIR.mkdir(parents=True, exist_ok=True)

IMAGE_DIR.mkdir(parents=True, exist_ok=True)
LABEL_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# CHECK MODEL
# ============================================================

if not MODEL_PATH.exists():

    print()
    print("ERROR: yolo11n.pt was not found.")
    print()
    print("Expected:")
    print(MODEL_PATH)
    print()

    raise SystemExit(1)


# ============================================================
# CHECK INPUT IMAGES
# ============================================================

extensions = {
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".webp"
}

images = sorted(
    [
        p
        for p in INPUT_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in extensions
    ]
)


if not images:

    print()
    print("No images found.")
    print()
    print("Put SUMO screenshots inside:")
    print(INPUT_DIR)
    print()

    raise SystemExit(0)


# ============================================================
# LOAD MODEL
# ============================================================

print()
print("=" * 70)
print("INTELLI-TRAFFIC SMALL VEHICLE AUTO LABELING")
print("=" * 70)
print()

print("Loading YOLO model...")
print(MODEL_PATH)

detection_model = AutoDetectionModel.from_pretrained(
    model_type="ultralytics",
    model_path=str(MODEL_PATH),
    confidence_threshold=CONFIDENCE,
    device="cpu"
)

print("Model loaded.")
print()

print(f"Images found : {len(images)}")
print(f"Confidence   : {CONFIDENCE}")
print(f"Slice size   : {SLICE_WIDTH} x {SLICE_HEIGHT}")
print()


# ============================================================
# CLASSES FILE
# ============================================================

with open(
    OUTPUT_DIR / "classes.txt",
    "w",
    encoding="utf-8"
) as f:

    for name in CLASS_NAMES:
        f.write(name + "\n")


# ============================================================
# STATISTICS
# ============================================================

total_detections = 0
processed = 0

counts = {
    "car": 0,
    "motorcycle": 0,
    "bus": 0,
    "truck": 0
}


# ============================================================
# PROCESS EACH IMAGE
# ============================================================

for index, image_path in enumerate(images, 1):

    print("-" * 70)

    print(
        f"[{index}/{len(images)}] "
        f"{image_path.name}"
    )

    try:

        # ----------------------------------------------------
        # Load image
        # ----------------------------------------------------

        image = Image.open(image_path).convert("RGB")

        width, height = image.size

        print(
            f"Image size: {width} x {height}"
        )

        # ----------------------------------------------------
        # SAHI sliced prediction
        # ----------------------------------------------------

        result = get_sliced_prediction(

            str(image_path),

            detection_model,

            slice_height=SLICE_HEIGHT,
            slice_width=SLICE_WIDTH,

            overlap_height_ratio=OVERLAP_HEIGHT,
            overlap_width_ratio=OVERLAP_WIDTH,

            perform_standard_pred=True,

            postprocess_type="NMS",

            postprocess_match_metric="IOU",

            postprocess_match_threshold=0.5,

            verbose=0
        )

        # ----------------------------------------------------
        # Preview
        # ----------------------------------------------------

        preview = image.copy()

        draw = ImageDraw.Draw(preview)

        # ----------------------------------------------------
        # Label file
        # ----------------------------------------------------

        label_path = LABEL_DIR / (
            image_path.stem + ".txt"
        )

        detections = 0

        with open(
            label_path,
            "w",
            encoding="utf-8"
        ) as label_file:

            # ------------------------------------------------
            # Process detections
            # ------------------------------------------------

            for prediction in result.object_prediction_list:

                original_id = int(
                    prediction.category.id
                )

                # Only vehicles
                if original_id not in VEHICLE_CLASSES:
                    continue

                dataset_id = VEHICLE_CLASSES[
                    original_id
                ]

                class_name = CLASS_NAMES[
                    dataset_id
                ]

                score = float(
                    prediction.score.value
                )

                bbox = prediction.bbox

                x1 = float(bbox.minx)
                y1 = float(bbox.miny)

                x2 = float(bbox.maxx)
                y2 = float(bbox.maxy)

                # ------------------------------------------------
                # Clamp coordinates
                # ------------------------------------------------

                x1 = max(0, min(width, x1))
                y1 = max(0, min(height, y1))

                x2 = max(0, min(width, x2))
                y2 = max(0, min(height, y2))

                box_width = x2 - x1
                box_height = y2 - y1

                if box_width <= 1 or box_height <= 1:
                    continue

                # ------------------------------------------------
                # YOLO normalized coordinates
                # ------------------------------------------------

                center_x = (
                    (x1 + x2) / 2
                ) / width

                center_y = (
                    (y1 + y2) / 2
                ) / height

                normalized_width = (
                    box_width / width
                )

                normalized_height = (
                    box_height / height
                )

                # ------------------------------------------------
                # Write YOLO label
                # ------------------------------------------------

                label_file.write(
                    f"{dataset_id} "
                    f"{center_x:.6f} "
                    f"{center_y:.6f} "
                    f"{normalized_width:.6f} "
                    f"{normalized_height:.6f}\n"
                )

                # ------------------------------------------------
                # Statistics
                # ------------------------------------------------

                detections += 1
                total_detections += 1

                counts[class_name] += 1

                # ------------------------------------------------
                # Draw preview
                # ------------------------------------------------

                draw.rectangle(
                    [
                        x1,
                        y1,
                        x2,
                        y2
                    ],
                    outline="red",
                    width=3
                )

                text = (
                    f"{class_name} "
                    f"{score:.2f}"
                )

                draw.text(
                    (
                        x1,
                        max(0, y1 - 18)
                    ),
                    text,
                    fill="red"
                )

        # ----------------------------------------------------
        # Copy original image
        # ----------------------------------------------------

        shutil.copy2(
            image_path,
            IMAGE_DIR / image_path.name
        )

        # ----------------------------------------------------
        # Save preview
        # ----------------------------------------------------

        preview.save(
            PREVIEW_DIR / image_path.name
        )

        processed += 1

        print(
            f"Vehicles detected: {detections}"
        )

    except Exception as e:

        print()
        print(
            "ERROR:"
        )

        print(e)

        print()


# ============================================================
# DATASET YAML
# ============================================================

yaml_path = OUTPUT_DIR / "data.yaml"

yaml_text = f"""path: {OUTPUT_DIR.as_posix()}
train: images
val: images

names:
  0: car
  1: motorcycle
  2: bus
  3: truck
"""

with open(
    yaml_path,
    "w",
    encoding="utf-8"
) as f:

    f.write(yaml_text)


# ============================================================
# FINAL REPORT
# ============================================================

print()
print("=" * 70)
print("AUTO LABELING FINISHED")
print("=" * 70)

print()

print(
    f"Images processed : {processed}"
)

print(
    f"Vehicles found   : {total_detections}"
)

print()

print("Vehicle counts:")

for name, count in counts.items():

    print(
        f"  {name:12s}: {count}"
    )

print()

print("Dataset:")
print(OUTPUT_DIR)

print()

print("Preview:")
print(PREVIEW_DIR)

print()

print("=" * 70)
print("NEXT STEP")
print("=" * 70)

print()

print(
    "Open the PREVIEW folder and inspect the boxes."
)

print()

print(
    "If vehicles are detected correctly, "
    "we can continue to training."
)

print()

print(
    "If still zero vehicles are detected, "
    "we should use SUMO's own vehicle positions "
    "to generate the labels instead of AI."
)

print()