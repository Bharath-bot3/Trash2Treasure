export default function Footer() {
  return (
    <footer className="bg-green-700 text-white py-4 text-center fixed bottom-0 left-0 w-full">
      <p className="text-sm">
        ♻️ Trash2Treasure | Building a Greener Tomorrow 🌍
      </p>
      <p className="text-xs mt-1">
        © {new Date().getFullYear()} Trash2Treasure Project. All rights reserved.
      </p>
    </footer>
  );
}
