import time
import cv2
import numpy as np
from ultralytics import YOLO
import threading
from collections import defaultdict

class CentroidTracker:
    def __init__(self, maxDisappeared=40, maxDistance=80):  
        self.nextObjectID = 0
        self.objects = {}
        self.disappeared = {}
        self.maxDisappeared = maxDisappeared
        self.maxDistance = maxDistance

    def register(self, centroid):
        self.objects[self.nextObjectID] = centroid
        self.disappeared[self.nextObjectID] = 0
        self.nextObjectID += 1

    def deregister(self, objectID):
        if objectID in self.objects:
            del self.objects[objectID]
        if objectID in self.disappeared:
            del self.disappeared[objectID]

    def update(self, inputRects):
        if len(inputRects) == 0:
            for objectID in list(self.disappeared.keys()):
                self.disappeared[objectID] += 1
                if self.disappeared[objectID] > self.maxDisappeared:
                    self.deregister(objectID)
            return self.objects

        inputCentroids = np.zeros((len(inputRects), 2), dtype="int")
        for (i, (x1, y1, x2, y2)) in enumerate(inputRects):
            cX = int((x1 + x2) / 2.0)
            cY = int((y1 + y2) / 2.0)
            inputCentroids[i] = (cX, cY)

        if len(self.objects) == 0:
            for i in range(len(inputCentroids)):
                self.register(tuple(inputCentroids[i]))
            return self.objects

        objectIDs = list(self.objects.keys())
        objectCentroids = list(self.objects.values())
        D = np.linalg.norm(np.array(objectCentroids)[:, None] - inputCentroids[None, :], axis=2)

        rows = D.min(axis=1).argsort()
        cols = D.argmin(axis=1)[rows]

        usedRows, usedCols = set(), set()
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

        unusedRows = set(range(0, D.shape[0])) - usedRows
        for row in unusedRows:
            objectID = objectIDs[row]
            self.disappeared[objectID] += 1
            if self.disappeared[objectID] > self.maxDisappeared:
                self.deregister(objectID)

        unusedCols = set(range(0, D.shape[1])) - usedCols
        for col in unusedCols:
            self.register(tuple(inputCentroids[col]))

        return self.objects


class WebcamStream:
    def __init__(self, src=0): 
        self.cap = cv2.VideoCapture(src)
        if not self.cap.isOpened():
            raise ValueError("❌ Could not open webcam.")
        self.ret, self.frame = self.cap.read()
        self.stopped = False
        threading.Thread(target=self.update, daemon=True).start()

    def update(self):
        while not self.stopped:
            self.ret, self.frame = self.cap.read()

    def read(self):
        return self.ret, self.frame

    def release(self):
        self.stopped = True
        self.cap.release()


def run_detection(
    user_id: str,
    model_path: str = "yolov8n.pt", 
    classes: list = None,
    conf: float = 0.35,
    reward_per_item: int = 5,
    duration: int = 60,
    imgsz: int = 640,
    frame_skip: int = 1 
):
    try:
        ws = WebcamStream(0) 
    except ValueError as e:
        print(e)
        return 0, 0, {}

    print(f"✅ Webcam opened for user {user_id}, loading model '{model_path}'...")
    model = YOLO(model_path)
    ct = CentroidTracker(maxDisappeared=40, maxDistance=80)

    if classes is None:
        classes = list(model.names.values())

    object_class_map = {}
    class_counts = defaultdict(int)

    print(f"✅ Detection started for user {user_id} (duration {duration}s)")
    fps_time = time.time()
    start_time = time.time()
    frame_count = 0

    while True:
        ret, frame = ws.read()
        if not ret:
            print("❌ Failed to grab frame")
            break

        frame_count += 1
        if frame_count % frame_skip == 0:
            results = model.predict(frame, imgsz=imgsz, conf=conf, verbose=False)
        else:
            results = []

        boxes_to_track = []
        current_classes = {}

        if len(results) > 0 and hasattr(results[0], "boxes") and len(results[0].boxes) > 0:
            boxes = results[0].boxes
            xyxy = boxes.xyxy.cpu().numpy()
            confs = boxes.conf.cpu().numpy()
            cls = boxes.cls.cpu().numpy().astype(int)

            for (bb, c, cl) in zip(xyxy, confs, cls):
                if c < conf:
                    continue
                class_name = model.names[int(cl)]
                if classes and class_name not in classes:
                    continue
                x1, y1, x2, y2 = map(int, bb)
                rect = (x1, y1, x2, y2)
                boxes_to_track.append(rect)
                current_classes[rect] = class_name

        objects = ct.update(boxes_to_track)

        for oid, centroid in objects.items():
            cx, cy = centroid
            chosen_box, chosen_class, min_dist = None, None, 1e9
            for rect, cname in current_classes.items():
                x1, y1, x2, y2 = rect
                bx, by = (x1 + x2) // 2, (y1 + y2) // 2
                d = np.hypot(bx - cx, by - cy)
                if d < min_dist:
                    min_dist = d
                    chosen_box, chosen_class = rect, cname

            if oid not in object_class_map and chosen_class is not None:
                object_class_map[oid] = chosen_class
                class_counts[chosen_class] += 1

            if chosen_box is not None and chosen_class is not None:
                x1, y1, x2, y2 = chosen_box
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 200, 0), 2)
                cv2.putText(frame, f"{chosen_class} ID:{oid}", (x1, y1 - 6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)

            cv2.circle(frame, (cx, cy), 4, (0,255,255), -1)

        total_count = len(object_class_map)
        reward_total = total_count * reward_per_item

        cv2.putText(frame, f"Count: {total_count}", (10,30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,0), 2)
        cv2.putText(frame, f"Reward: {reward_total}", (10,65), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,255), 2)
        fps = 1.0 / (time.time() - fps_time + 1e-6)
        fps_time = time.time()
        cv2.putText(frame, f"FPS: {int(fps)}", (10,100), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200,200,200), 2)

        y = 140
        for cname, cnt in class_counts.items():
            cv2.putText(frame, f"{cname}: {cnt}", (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200,200,200), 2)
            y += 28

        cv2.imshow("Detection Running", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("⏹ Manual stop pressed.")
            break

        if time.time() - start_time > duration:
            print(f"⏱ {duration} seconds elapsed, stopping detection.")
            break

    ws.release()
    cv2.destroyAllWindows()

    return total_count, reward_total, dict(class_counts)
