import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import { auth, db } from "../backend/firebase";
import { onAuthStateChanged } from "firebase/auth";

export default function Home() {
  const navigate = useNavigate();
  const [user, setUser] = useState(undefined);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const unsubscribe = onAuthStateChanged(auth, (currentUser) => {
      setUser(currentUser);
      setLoading(false);
    });
    return unsubscribe;
  }, []);

  const handleGetStarted = () => {
    if (user) navigate("/dashboard");
    else navigate("/signup");
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-white">
        Loading...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-r from-green-400 via-blue-500 to-purple-600 text-white">
      <motion.div
        initial={{ opacity: 0, y: 50 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 1 }}
        className="flex flex-col items-center justify-center h-screen"
      >
        <h1 className="text-5xl font-extrabold mb-6">Trash2Treasure</h1>
        <p className="text-xl max-w-2xl text-center">
          Turning non-biodegradable waste into rewards! Join us in making the
          world cleaner, one dump at a time.
        </p>
        <button
          onClick={handleGetStarted}
          className="mt-6 px-6 py-3 bg-yellow-400 text-black font-bold rounded-lg hover:scale-105 transition"
        >
          Get Started
        </button>
      </motion.div>
    </div>
  );
}
