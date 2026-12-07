"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  FlaskConical,
  LayoutDashboard,
  ListOrdered,
  Menu,
  Moon,
  Search,
  Sparkles,
  Sun,
  X,
  Zap,
} from "lucide-react";
import { api } from "@/lib/api";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/queue", label: "Audit Queue & ROI", icon: ListOrdered },
  { href: "/inspector", label: "Meter Inspector", icon: Search },
  { href: "/active-learning", label: "Active Learning", icon: Sparkles },
  { href: "/models", label: "Drift & Model Lab", icon: FlaskConical },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [dark, setDark] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [backendStatus, setBackendStatus] = useState<{ ok: boolean; model: string; active: number }>({
    ok: false,
    model: "Connecting...",
    active: 39613,
  });

  useEffect(() => {
    const saved = typeof window !== "undefined" ? window.localStorage.getItem("smw-theme") : null;
    if (saved === "dark") {
      setDark(true);
      document.documentElement.classList.add("dark");
    }
  }, []);

  useEffect(() => {
    let mounted = true;
    api
      .health()
      .then((h) => {
        if (mounted) {
          setBackendStatus({ ok: h.status === "ok", model: h.model_name, active: h.active_meters });
        }
      })
      .catch(() => {
        if (mounted) {
          setBackendStatus((prev) => ({ ...prev, ok: false, model: "API offline" }));
        }
      });
    return () => {
      mounted = false;
    };
  }, []);

  const toggleTheme = () => {
    const next = !dark;
    setDark(next);
    document.documentElement.classList.toggle("dark", next);
    window.localStorage.setItem("smw-theme", next ? "dark" : "light");
  };

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      {/* Mobile top bar */}
      <header
        className="lg:hidden sticky top-0 z-30 flex items-center justify-between px-4 py-3 border-b"
        style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}
      >
        <Link href="/" className="flex items-center gap-2 font-display font-semibold text-base">
          <Zap className="w-5 h-5" style={{ color: "var(--accent)" }} />
          <span>Theft Watchdog</span>
        </Link>
        <div className="flex items-center gap-2">
          <button
            onClick={toggleTheme}
            className="p-2 rounded-md border"
            style={{ borderColor: "var(--border-subtle)" }}
            aria-label="Toggle theme"
          >
            {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            className="p-2 rounded-md border"
            style={{ borderColor: "var(--border-subtle)" }}
            aria-label="Toggle navigation"
          >
            {mobileOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
          </button>
        </div>
      </header>

      {/* Sidebar rail */}
      <aside
        className={`${
          mobileOpen ? "block" : "hidden"
        } lg:block lg:w-64 lg:shrink-0 lg:sticky lg:top-0 lg:h-screen border-r flex flex-col justify-between z-20`}
        style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}
      >
        <div className="p-5 flex flex-col h-full justify-between">
          <div>
            <Link href="/" className="hidden lg:flex items-center gap-2.5 mb-1">
              <div
                className="w-8 h-8 rounded-lg flex items-center justify-center"
                style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent)" }}
              >
                <Zap className="w-4 h-4" />
              </div>
              <div>
                <div className="font-display font-semibold text-sm leading-tight">Theft Watchdog</div>
                <div className="text-xs" style={{ color: "var(--text-secondary)" }}>
                  Grid Audit Console
                </div>
              </div>
            </Link>

            <nav className="mt-6 space-y-1">
              {NAV_ITEMS.map((item) => {
                const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
                const Icon = item.icon;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors"
                    style={{
                      backgroundColor: active ? "var(--accent-soft)" : "transparent",
                      color: active ? "var(--accent)" : "var(--text-secondary)",
                    }}
                  >
                    <Icon className="w-4 h-4 shrink-0" />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </nav>
          </div>

          <div className="space-y-3 pt-4 border-t" style={{ borderColor: "var(--border-subtle)" }}>
            <div className="panel-subtle p-3 space-y-1.5 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-medium flex items-center gap-1.5">
                  <Activity
                    className="w-3.5 h-3.5"
                    style={{ color: backendStatus.ok ? "var(--signal-low)" : "var(--signal-watch)" }}
                  />
                  {backendStatus.ok ? "Engine live" : "Connecting"}
                </span>
                <span
                  className="w-2 h-2 rounded-full"
                  style={{ backgroundColor: backendStatus.ok ? "var(--signal-low)" : "var(--signal-watch)" }}
                />
              </div>
              <div className="font-mono-code text-[11px] truncate" style={{ color: "var(--text-secondary)" }}>
                {backendStatus.model}
              </div>
              <div style={{ color: "var(--text-muted)" }}>
                {backendStatus.active.toLocaleString()} active meters
              </div>
            </div>

            <button
              onClick={toggleTheme}
              className="hidden lg:flex w-full items-center justify-between px-3 py-2 rounded-lg text-xs font-medium border transition-colors cursor-pointer"
              style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}
            >
              <span>{dark ? "Daylight mode" : "Night shift mode"}</span>
              {dark ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
            </button>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 min-w-0">
        <div className="max-w-[1400px] mx-auto px-4 sm:px-6 lg:px-8 py-6">{children}</div>
      </main>
    </div>
  );
}
