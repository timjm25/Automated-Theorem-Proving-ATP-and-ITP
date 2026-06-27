import { BrowserRouter, Routes, Route } from "react-router-dom";
import Navbar from "./components/Navbar";
import Dashboard from "./pages/Dashboard";
import ProofStudio from "./pages/ProofStudio";
import Library from "./pages/Library";
import KnowledgeGraphPage from "./pages/KnowledgeGraph";
import Benchmarks from "./pages/Benchmarks";

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-surface">
        <Navbar />
        <main className="max-w-screen-2xl mx-auto px-6 pt-20 pb-12">
          <Routes>
            <Route path="/"           element={<Dashboard />} />
            <Route path="/studio"     element={<ProofStudio />} />
            <Route path="/library"    element={<Library />} />
            <Route path="/graph"      element={<KnowledgeGraphPage />} />
            <Route path="/benchmarks" element={<Benchmarks />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
