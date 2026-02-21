# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncio
import uvicorn
import firebase_admin
from firebase_admin import credentials, firestore
from detect_module import run_detection

# ---------- Config ----------
FIREBASE_KEY_PATH = "firebase_config.json"  # your file
MODEL_PATH = "yolov8n.pt"
DETECTION_CLASSES = ["bottle", "can", "glass"]
CONF_THRESHOLD = 0.35
REWARD_PER_ITEM = 5
DETECTION_DURATION = 15  # seconds

# ---------- Firebase init ----------
if not firebase_admin._apps:
    cred = credentials.Certificate(FIREBASE_KEY_PATH)
    firebase_admin.initialize_app(cred)
db = firestore.client()
users_col = db.collection("users")

# ---------- FastAPI ----------
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # lock this down in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class DetectionRequest(BaseModel):
    user_id: str

@app.get("/")
def root():
    return {"message": "Backend up"}

@app.post("/start-detection/")
async def start_detection(req: DetectionRequest):
    user_id = req.user_id
    print(f"🚀 Received start-detection for user: {user_id}")

    # run detection in thread so it doesn't block event loop
    try:
        total_count, reward_total, class_counts = await asyncio.to_thread(
            run_detection,
            user_id,
            MODEL_PATH,
            DETECTION_CLASSES,
            CONF_THRESHOLD,
            REWARD_PER_ITEM,
            DETECTION_DURATION
        )
    except Exception as e:
        print("❌ Detection failed:", e)
        return {"status": "error", "message": str(e)}

    # Update Firestore: increment waste/rewards and merge class_counts
    user_ref = users_col.document(user_id)
    user_doc = user_ref.get()
    if user_doc.exists:
        data = user_doc.to_dict()
        # increment totals
        user_ref.update({
            "waste": firestore.Increment(total_count),
            "rewards": firestore.Increment(reward_total)
        })
        # merge class_counts
        prev = data.get("class_counts", {})
        merged = dict(prev)  # copy
        for k, v in (class_counts or {}).items():
            merged[k] = merged.get(k, 0) + v
        user_ref.update({"class_counts": merged})
    else:
        # create new document if missing
        user_ref.set({
            "waste": total_count,
            "rewards": reward_total,
            "class_counts": class_counts or {}
        })

    print(f"✅ Detection done for {user_id}: total={total_count}, reward={reward_total}, per-class={class_counts}")
    return {
        "status": "success",
        "waste_added": total_count,
        "rewards_added": reward_total,
        "class_counts": class_counts or {}
    }

@app.get("/get-user/{user_id}")
def get_user(user_id: str):
    doc = users_col.document(user_id).get()
    if not doc.exists:
        return {"error": "User not found"}
    return doc.to_dict()

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
