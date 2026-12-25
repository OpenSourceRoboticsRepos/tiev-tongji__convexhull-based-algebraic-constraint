"""Write the segmentation files the SLAM code reads (replication file).

One text file per image, named by its index in rgb.txt; one line per object:
  instance_id track_id class_id confidence x1 y1 x2 y2 ...
as parsed by Frame::ReadSegDetections. instance_id is the position in the file
(it indexes a vector there); track_id is read and discarded by the released
code. The confidence is SAM's predicted IoU: the code uses only objects with
confidence >= 0.95 for pose optimisation and bundle adjustment, a level that
YOLO box scores seldom reach. This is an inference, the authors do not say it.
"""
import argparse
import os
import time
import urllib.request

import cv2
import numpy as np
import torch
from segment_anything import SamPredictor, sam_model_registry
from ultralytics import YOLO

WEIGHTS = {
    "yolov8x.pt": "https://github.com/ultralytics/assets/releases/download/v8.2.0/yolov8x.pt",
    "sam_vit_b_01ec64.pth": "https://dl.fbaipublicfiles.com/segment_anything/sam_vit_b_01ec64.pth",
}


def fetch(folder):
    """Download the pretrained weights once."""
    os.makedirs(folder, exist_ok=True)
    for name, url in WEIGHTS.items():
        path = os.path.join(folder, name)
        if not os.path.exists(path):
            urllib.request.urlretrieve(url, path + ".part")
            os.rename(path + ".part", path)


def largest_contour(mask):
    """Outline of the largest connected region, or None."""
    contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    best = max(contours, key=cv2.contourArea)
    return best.reshape(-1, 2) if len(best) >= 3 and cv2.contourArea(best) > 0 else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sequence")
    parser.add_argument("output")
    parser.add_argument("--weights", default="/data/weights")
    parser.add_argument("--conf", type=float, default=0.5, help="YOLO box threshold")
    args = parser.parse_args()

    fetch(args.weights)
    os.makedirs(args.output, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    yolo = YOLO(os.path.join(args.weights, "yolov8x.pt"))
    sam = sam_model_registry["vit_b"](checkpoint=os.path.join(args.weights, "sam_vit_b_01ec64.pth"))
    predictor = SamPredictor(sam.to(device))

    with open(os.path.join(args.sequence, "rgb.txt")) as stream:
        names = [line.split()[1] for line in stream if line.strip() and line[0] != "#"]
    start, objects, strong = time.time(), 0, 0
    for index, name in enumerate(names):
        path = os.path.join(args.output, "%06d.txt" % index)
        if os.path.exists(path):
            continue
        image = cv2.imread(os.path.join(args.sequence, name))
        boxes = yolo.predict(image, conf=args.conf, device=device, verbose=False)[0].boxes
        lines = []
        if len(boxes):
            predictor.set_image(image, image_format="BGR")
            prompts = predictor.transform.apply_boxes_torch(boxes.xyxy.to(device), image.shape[:2])
            masks, scores, _ = predictor.predict_torch(None, None, boxes=prompts, multimask_output=False)
            for mask, score, label in zip(masks[:, 0].cpu().numpy(), scores[:, 0].tolist(), boxes.cls.int().tolist()):
                outline = largest_contour(mask)
                if outline is None:
                    continue
                points = " ".join("%d %d" % (x, y) for x, y in outline)
                number = len(lines)
                lines.append("%d %d %d %.4f %s\n" % (number, number, label, score, points))
                objects += 1
                strong += score >= 0.95
        with open(path + ".part", "w") as stream:
            stream.writelines(lines)
        os.rename(path + ".part", path)
        if index % 100 == 0:
            print("%d/%d  %.0f s" % (index, len(names), time.time() - start), flush=True)
    print("done: %d images, %d objects, %d with confidence >= 0.95, %.0f s on %s"
          % (len(names), objects, strong, time.time() - start, device))


if __name__ == "__main__":
    main()
