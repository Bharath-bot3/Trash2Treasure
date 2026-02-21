import { Link, useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import { auth } from "../backend/firebase";
import { signOut } from "firebase/auth";

export default function Navbar() {
  const [user, setUser] = useState(undefined);
  const navigate = useNavigate();

  useEffect(() => {
    const unsubscribe = auth.onAuthStateChanged(u => setUser(u));
    return unsubscribe;
  }, []);

  const handleLogout = async () => {
    await signOut(auth);
    navigate("/signin");
  };

  if (user === undefined) return null; // wait for auth state

  return (
    <nav className="flex justify-between items-center px-8 py-4 bg-gradient-to-r from-blue-600 to-purple-700 text-white fixed w-full top-0 shadow-lg z-50">
      <h2 className="text-2xl font-bold">Trash2Treasure</h2>
      <div className="space-x-6">
        <Link to="/" className="hover:text-yellow-300">Home</Link>

        {!user && (
          <>
            <Link to="/signin" className="hover:text-yellow-300">Sign In</Link>
            <Link to="/signup" className="hover:text-yellow-300">Sign Up</Link>
          </>
        )}

        {user && (
          <>
            <Link to="/dashboard" className="hover:text-yellow-300">Dashboard</Link>
            <button
              onClick={handleLogout}
              className="bg-red-500 px-4 py-1 rounded hover:bg-red-600"
            >
              Log Out
            </button>
          </>
        )}
      </div>
    </nav>
  );
}
