"""Sample a single 16:9 clip into the input archive for Astra."""
import argparse
from pathlib import Path
from zipfile import ZipFile
import cv2

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("video", type=Path)
parser.add_argument("--output", type=Path, default=Path("desk-frames.zip"))
args = parser.parse_args()
capture = cv2.VideoCapture(str(args.video))
try:
    count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    if count < 60:
        parser.error("Use a readable clip with at least 60 frames.")
    samples = {round(i * (count - 1) / 59) for i in range(60)}
    images = []
    for i in range(count):
        if not capture.grab():
            parser.error(f"Could not decode frame {i}.")
        if i in samples:
            ok, image = capture.retrieve()
            if not ok:
                parser.error(f"Could not retrieve frame {i}.")
            h, w = image.shape[:2]
            if round(h * 1024 / w) != 576:
                parser.error("Crop the source to landscape 16:9 first.")
            ok, data = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 95])
            if not ok:
                parser.error("JPEG encoding failed.")
            images.append(data.tobytes())
finally:
    capture.release()
with ZipFile(args.output, "x") as archive:
    for i, image in enumerate(images):
        archive.writestr(f"desk/frame_{i:04d}.jpg", image)
print(f"Saved {len(images)} frames to {args.output}")
