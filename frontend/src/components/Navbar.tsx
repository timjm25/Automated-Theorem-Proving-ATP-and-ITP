import { Link, useLocation } from "react-router-dom";

const NAV = [
  { to: "/",           label: "Dashboard"      },
  { to: "/studio",     label: "Proof Studio"   },
  { to: "/library",    label: "Library"        },
  { to: "/graph",      label: "Knowledge Graph"},
  { to: "/benchmarks", label: "Benchmarks"     },
];

export default function Navbar() {
  const { pathname } = useLocation();
  return (
    <nav className="fixed top-0 left-0 right-0 z-50 border-b border-border bg-surface/95 backdrop-blur">
      <div className="max-w-screen-2xl mx-auto px-6 h-14 flex items-center gap-8">
        <Link to="/" className="flex items-center gap-2 shrink-0">
          <span className="text-accent font-bold text-xl">Atlas</span>
          <span className="text-muted text-xs hidden sm:block">ATP+ITP Platform</span>
        </Link>
        <div className="flex items-center gap-1 overflow-x-auto">
          {NAV.map(({ to, label }) => (
            <Link
              key={to}
              to={to}
              className={`px-3 py-1.5 rounded-md text-sm whitespace-nowrap transition-colors ${
                pathname === to
                  ? "bg-accent/20 text-accent font-medium"
                  : "text-muted hover:text-gray-200 hover:bg-card"
              }`}
            >
              {label}
            </Link>
          ))}
        </div>
        <div className="ml-auto flex items-center gap-2">
          <a
            href="http://localhost:8000/docs"
            target="_blank"
            rel="noopener noreferrer"
            className="btn-ghost text-xs py-1"
          >
            API Docs
          </a>
        </div>
      </div>
    </nav>
  );
}
