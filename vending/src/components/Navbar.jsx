import { Link } from "react-router-dom";

export default function Navbar() {
  return (
    <nav className="bg-green-700 text-white px-6 py-4 shadow-md flex justify-between items-center">
      {/* Logo */}
      <Link to="/" className="text-2xl font-bold">
        🌱 Trash2Treasure
      </Link>

      {/* Links */}
      <div className="space-x-6 hidden md:flex">
        <Link to="/" className="hover:text-green-200 transition">
          Home
        </Link>
        <Link to="/scanner" className="hover:text-green-200 transition">
          Start
        </Link>
      </div>
    </nav>
  );
}
