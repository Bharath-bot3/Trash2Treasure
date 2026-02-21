import { useNavigate } from "react-router-dom";
import { Scanner } from "@yudiel/react-qr-scanner";
import { db } from "../firebase";
import { doc, getDoc } from "firebase/firestore";

export default function QRScannerPage() {
  const navigate = useNavigate();

  const handleScan = async (results) => {
    if (!results || results.length === 0) return;
    const qrValue = results[0]?.rawValue;
    if (!qrValue) return;

    console.log("✅ Scanned QR Value:", qrValue);

    try {
      const userRef = doc(db, "users", qrValue);
      const userSnap = await getDoc(userRef);
      console.log(userRef);

      if (userSnap.exists()) {
        // Navigate to vending page
        navigate(`/user/${qrValue}`, { state: userSnap.data(), userId: qrValue });
      } else {
        alert("❌ User not found in database.");
        navigate("/");
      }
    } catch (err) {
      console.error("Error fetching user:", err);
      alert("⚠️ Error reading QR. Try again.");
      navigate("/");
    }
  };

  return (
    <div className="h-[calc(100vh-80px)] flex flex-col items-center justify-center bg-green-50">
      <h2 className="text-2xl font-bold text-green-800 mb-4">
        📷 Scan Your QR Code
      </h2>
      <div className="w-80 h-80 border-4 border-green-600 rounded-2xl overflow-hidden shadow-lg">
        <Scanner
          onScan={handleScan}
          onError={(error) => console.error("Scanner error:", error)}
          constraints={{ facingMode: "environment" }}
        />
      </div>
    </div>
  );
}
