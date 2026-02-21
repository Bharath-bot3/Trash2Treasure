# detect_count_webcam.py
# Usage examples:
#  python detect_count_webcam.py                 # uses yolov8n.pt pretrained, counts 'bottle'
#  python detect_count_webcam.py --model best.pt --classes bottle,can,glass --reward 5

import argparse
import time
import cv2
import numpy as np
from ultralytics import YOLO

# ---------- Simple CentroidTracker (no extra libs) ----------
class CentroidTracker:
    def __init__(self, maxDisappeared=40, maxDistance=80):
        self.nextObjectID = 0
        self.objects = dict()        # objectID -> centroid (x,y)
        self.disappeared = dict()    # objectID -> frames disappeared
        self.maxDisappeared = maxDisappeared
        self.maxDistance = maxDistance

    def register(self, centroid):
        self.objects[self.nextObjectID] = centroid
        self.disappeared[self.nextObjectID] = 0
        self.nextObjectID += 1

    def deregister(self, objectID):
        del self.objects[objectID]
        del self.disappeared[objectID]

    def update(self, inputRects):
        # inputRects: list of (startX, startY, endX, endY)
        if len(inputRects) == 0:
            # mark all as disappeared
            for objectID in list(self.disappeared.keys()):
                self.disappeared[objectID] += 1
                if self.disappeared[objectID] > self.maxDisappeared:
                    self.deregister(objectID)
            return self.objects

        # compute input centroids
        inputCentroids = np.zeros((len(inputRects), 2), dtype="int")
        for (i, (x1, y1, x2, y2)) in enumerate(inputRects):
            cX = int((x1 + x2) / 2.0)
            cY = int((y1 + y2) / 2.0)
            inputCentroids[i] = (cX, cY)

        # if no existing objects, register all
        if len(self.objects) == 0:
            for i in range(0, len(inputCentroids)):
                self.register(tuple(inputCentroids[i]))
            return self.objects

        # match existing objects to new centroids
        objectIDs = list(self.objects.keys())
        objectCentroids = list(self.objects.values())

        D = np.linalg.norm(np.array(objectCentroids)[:, None] - inputCentroids[None, :], axis=2)  # shape (Nobj, Ninput)

        rows = D.min(axis=1).argsort()
        cols = D.argmin(axis=1)[rows]

        usedRows = set()
        usedCols = set()
        for (row, col) in zip(rows, cols):
            if row in usedRows or col in usedCols:
                continue
            if D[row, col] > self.maxDistance:
                continue

            objectID = objectIDs[row]
            self.objects[objectID] = tuple(inputCentroids[col])
            self.disappeared[objectID] = 0

            usedRows.add(row)
            usedCols.add(col)

        # unmatched rows -> mark disappeared
        unusedRows = set(range(0, D.shape[0])) - usedRows
        for row in unusedRows:
            objectID = objectIDs[row]
            self.disappeared[objectID] += 1
            if self.disappeared[objectID] > self.maxDisappeared:
                self.deregister(objectID)

        # unmatched cols -> register new objects
        unusedCols = set(range(0, D.shape[1])) - usedCols
        for col in unusedCols:
            self.register(tuple(inputCentroids[col]))

        return self.objects

# ---------- Helper ----------
def to_numpy(tensor_or_array):
    try:
        return tensor_or_array.cpu().numpy()
    except Exception:
        return np.array(tensor_or_array)

# ---------- Main ----------
def main(args):
    # load model (works with yolov8n.pt or your trained best.pt)
    model = YOLO(args.model)
    print("Loaded model:", args.model)
    names = model.names  # dict or list

    # prepare class filtering
    if args.classes:
        wanted = [c.strip() for c in args.classes.split(",") if c.strip()]
        # map names -> class ids
        wanted_ids = {i for i,n in names.items() if n in wanted}
        if len(wanted_ids) == 0:
            print("Warning: none of the requested classes found in model.names. Available:", list(names.values()))
    else:
        # default: try to count bottles only (COCO)
        wanted = ["bottle"]
        wanted_ids = {i for i,n in names.items() if n in wanted}
        print("No --classes provided. Defaulting to:", wanted)

    ct = CentroidTracker(maxDisappeared=args.max_disappeared, maxDistance=args.max_distance)
    seen_ids = set()  # unique object IDs seen so far

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("ERROR: Could not open webcam.")
        return

    fps_time = time.time()
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # run model inference (fast)
        results = model(frame, imgsz=args.imgsz, conf=args.conf)
        boxes_to_track = []

        # results[0].boxes may be empty
        if len(results) > 0 and hasattr(results[0], "boxes") and len(results[0].boxes) > 0:
            boxes = results[0].boxes
            xyxy = to_numpy(boxes.xyxy)
            confs = to_numpy(boxes.conf) if hasattr(boxes, "conf") else np.ones(len(xyxy))
            cls = to_numpy(boxes.cls).astype(int) if hasattr(boxes, "cls") else np.zeros(len(xyxy), dtype=int)

            for (bb, c, cl) in zip(xyxy, confs, cls):
                if c < args.conf:
                    continue
                if len(wanted_ids) > 0 and int(cl) not in wanted_ids:
                    continue
                x1, y1, x2, y2 = map(int, bb)
                boxes_to_track.append((x1, y1, x2, y2))

        # update tracker
        objects = ct.update(boxes_to_track)

        # draw detections and labels (map object centroids back to boxes if possible)
        # We will link the tracked centroids to nearest boxes_to_track to draw bboxes with IDs.
        for oid, centroid in objects.items():
            cx, cy = centroid
            # find nearest box center
            chosen_box = None
            min_dist = 1e9
            for (x1, y1, x2, y2) in boxes_to_track:
                bx = int((x1 + x2) / 2)
                by = int((y1 + y2) / 2)
                d = np.hypot(bx - cx, by - cy)
                if d < min_dist:
                    min_dist = d
                    chosen_box = (x1, y1, x2, y2)
            if chosen_box is not None:
                x1, y1, x2, y2 = chosen_box
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 200, 0), 2)
                label = f"ID:{oid}"
                cv2.putText(frame, label, (x1, y1 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
            # draw centroid
            cv2.circle(frame, (cx, cy), 4, (0,255,255), -1)

            # record as seen
            seen_ids.add(oid)

        total_count = len(seen_ids)
        reward_total = total_count * args.reward

        # overlay info
        cv2.putText(frame, f"Active: {len(objects)}  Total (unique): {total_count}", (10,30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,0), 2)
        cv2.putText(frame, f"Reward: {reward_total}", (10,65),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,255), 2)

        # show FPS
        fps = 1.0 / (time.time() - fps_time + 1e-6)
        fps_time = time.time()
        cv2.putText(frame, f"FPS: {int(fps)}", (10,100), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200,200,200), 2)

        cv2.imshow("Non-biodeg Detect & Count", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("Session total unique non-biodegradable objects:", total_count)
    print("Total reward:", reward_total)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", type=str, default="yolov8n.pt", help="path to model (yolov8n.pt or your best.pt)")
    p.add_argument("--classes", type=str, default="", help="comma-separated class names to count (e.g. bottle,can,glass)")
    p.add_argument("--conf", type=float, default=0.35, help="confidence threshold")
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--reward", type=float, default=1.0, help="amount per detected item")
    p.add_argument("--max_distance", type=int, default=80, help="tracker max distance (pixels)")
    p.add_argument("--max_disappeared", type=int, default=40, help="frames before an object is deregistered")
    args = p.parse_args()
    main(args)
