// frontend/src/pages/UserDetails.jsx
import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { doc, onSnapshot } from "firebase/firestore";
import { db } from "../firebase"; // adjust path if your firebase helper is elsewhere

export default function UserDetails() {
  const { id } = useParams(); // route: /user/:id
  const navigate = useNavigate();

  const [user, setUser] = useState(null);
  const [detecting, setDetecting] = useState(false);

  useEffect(() => {
    if (!id) return;
    const userRef = doc(db, "users", id);
    const unsub = onSnapshot(userRef, (snap) => {
      if (snap.exists()) setUser({ id: snap.id, ...snap.data() });
      else setUser(null);
    }, (err) => {
      console.error("Firestore listener error:", err);
    });
    return () => unsub();
  }, [id]);

  const startDetection = async () => {
    if (!id) return alert("Missing user id");
    setDetecting(true);
    try {
      const res = await fetch("http://127.0.0.1:8000/start-detection/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_id: id }),
      });
      const data = await res.json();
      if (!res.ok) {
        console.error("Backend error:", data);
        alert("Detection failed: " + (data.message || data.detail || "unknown"));
      } else {
        // Firestore listener will automatically update `user`
        alert("Detection finished. Results updated in profile.");
      }
    } catch (err) {
      console.error("Network error:", err);
      alert("Could not call backend. Is the server running?");
    } finally {
      setDetecting(false);
    }
  };

  if (!user) {
    return (
      <div className="h-screen flex items-center justify-center">
        <p>Loading user data...</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center justify-center min-h-screen bg-green-50 p-6">
      <div className="bg-white rounded-2xl shadow-lg p-6 w-full max-w-md text-center">
        <h2 className="text-2xl font-bold text-green-700 mb-4">User Details</h2>

        <p><strong>Name:</strong> {user.name}</p>
        <p><strong>Email:</strong> {user.email}</p>

        <div className="mt-4 text-left">
          <p><strong>Total waste:</strong> {user.waste || 0}</p>
          <p><strong>Rewards:</strong> {user.rewards || 0}</p>
        </div>

        <div className="mt-4 text-left">
          <h4 className="font-semibold">Breakdown:</h4>
          {user.class_counts && Object.keys(user.class_counts).length > 0 ? (
            <ul className="list-disc list-inside">
              {Object.entries(user.class_counts).map(([cls, cnt]) => (
                <li key={cls}>{cls}: {cnt}</li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-gray-500">No breakdown yet.</p>
          )}
        </div>

        <button
          onClick={startDetection}
          disabled={detecting}
          className="mt-6 px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50"
        >
          {detecting ? "Detecting..." : "Start Detection"}
        </button>

        <button onClick={() => navigate("/")} className="mt-3 px-6 py-2 bg-gray-300 rounded-lg">
          Back
        </button>
      </div>
    </div>
  );
}
