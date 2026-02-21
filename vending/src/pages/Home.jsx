import { useNavigate } from "react-router-dom";

export default function Home() {
  const navigate = useNavigate();

  return (
    <div className="h-[calc(100vh-80px)] overflow-y-auto flex flex-col items-center justify-center bg-green-100 text-center">
      <h1 className="text-4xl font-bold text-green-800 mb-4">
        🌱 TRASH2TREASURE RVM
      </h1>
      <p className="text-lg text-green-700 max-w-xl mb-8">
        Our Reverse Vending Machine (RVM) helps collect bulk non-biodegradable
        waste, rewards users, and promotes a greener future.
      </p>
      <button
        onClick={() => navigate("/scanner")}
        className="px-6 py-3 bg-green-600 text-white rounded-2xl shadow-lg hover:bg-green-700"
      >
        ▶ Start
      </button>
    </div>
  );
}
