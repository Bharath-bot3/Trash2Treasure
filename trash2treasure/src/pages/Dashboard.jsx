import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { auth, db } from "../backend/firebase";
import { signOut } from "firebase/auth";
import { doc, getDoc, updateDoc } from "firebase/firestore";
import { QRCodeSVG } from "qrcode.react";
import { motion } from "framer-motion";

export default function Dashboard() {
  const [user, setUser] = useState(null);
  const [rewards, setRewards] = useState(0);
  const navigate = useNavigate();

  useEffect(() => {
    const unsubscribe = auth.onAuthStateChanged(async (u) => {
      if (u) {
        setUser(u);
        // Fetch user data
        const docRef = doc(db, "users", u.uid);
        const docSnap = await getDoc(docRef);
        if (docSnap.exists()) setRewards(docSnap.data().rewards || 0);
      } else {
        navigate("/signin");
      }
    });
    return unsubscribe;
  }, [navigate]);

  // const handleLogout = async () => {
  //   await signOut(auth);
  //   navigate("/signin");
  // };

  

  if (!user) return <div className="min-h-screen flex items-center justify-center text-white">Loading...</div>;

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-r from-purple-500 to-pink-500 text-white p-6">
      <motion.div initial={{ opacity: 0, y: 50 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6 }} className="max-w-lg w-full bg-white text-black rounded-2xl shadow-2xl p-6 space-y-6">
        <h1 className="text-3xl font-bold text-center text-purple-700">Welcome, {user.email}</h1>

      
        <div className="flex flex-col items-center">
          <h2 className="text-xl font-semibold mb-2">Your QR Code</h2>
          <QRCodeSVG value={user.uid} size={180} />
          <p className="text-sm mt-1 text-gray-600 text-center">Scan this at the Trash2Treasure machine</p>
        </div>

        <div className="bg-purple-100 p-4 rounded-lg text-center">
          <h2 className="text-xl font-semibold text-purple-700">Your Rewards</h2>
          <p className="mt-1 text-lg">
            {rewards} <span className="font-bold text-green-600">points 🎉</span>
          </p>
        </div>

       
        
      </motion.div>
    </div>
  );
}
