"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BookOpen,
  Box,
  ClipboardCheck,
  ExternalLink,
  FileText,
  FlaskConical,
  LayoutDashboard,
  ListOrdered,
  Menu,
  Moon,
  RefreshCw,
  Search,
  Sparkles,
  Sun,
  X,
  Zap,
} from "lucide-react";
import { api } from "@/lib/api";
import { ToastProvider } from "@/components/ToastProvider";
import { MeterQuickJumpModal } from "@/components/MeterQuickJumpModal";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: LayoutDashboard, badge: null },
  { href: "/methodology", label: "Data & SSL Study", icon: BookOpen, badge: "SSL" },
  { href: "/models", label: "Drift & Model Lab", icon: FlaskConical, badge: "59" },
  { href: "/queue", label: "Audit Queue & ROI", icon: ListOrdered, badge: null },
  { href: "/inspector", label: "Meter Inspector", icon: Search, badge: null },
  { href: "/active-learning", label: "Active Learning", icon: Sparkles, badge: null },
  { href: "/grid-3d", label: "3D Grid Twin", icon: Box, badge: "3D" },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [dark, setDark] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [backendStatus, setBackendStatus] = useState<{ ok: boolean; model: string; active: number }>({
    ok: false,
    model: "Connecting...",
    active: 39613,
  });
  const [caseSummary, setCaseSummary] = useState<{ dispatched: number; confirmed: number } | null>(null);
  const [checkingHealth, setCheckingHealth] = useState(false);

  useEffect(() => {
    setDark(document.documentElement.classList.contains("dark"));
  }, []);

  const checkHealthAndCases = useCallback(() => {
    setCheckingHealth(true);
    Promise.allSettled([api.health(), api.cases()])
      .then(([healthRes, casesRes]) => {
        if (healthRes.status === "fulfilled") {
          const h = healthRes.value;
          setBackendStatus({ ok: h.status === "ok", model: h.model_name, active: h.active_meters });
        } else {
          setBackendStatus((prev) => ({ ...prev, ok: false, model: "API offline" }));
        }
        if (casesRes.status === "fulfilled") {
          const counts = casesRes.value.counts;
          setCaseSummary({
            dispatched: counts.dispatched || 0,
            confirmed: counts.confirmed_theft || 0,
          });
        }
      })
      .finally(() => setCheckingHealth(false));
  }, []);

  useEffect(() => {
    checkHealthAndCases();
  }, [checkHealthAndCases]);

  useEffect(() => {
    if (!mobileOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setMobileOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [mobileOpen]);

  const toggleTheme = () => {
    const next = !dark;
    setDark(next);
    document.documentElement.classList.toggle("dark", next);
    window.localStorage.setItem("smw-theme", next ? "dark" : "light");
  };

  const currentNav = NAV_ITEMS.find((n) => (n.href === "/" ? pathname === "/" : pathname.startsWith(n.href)));

  return (
    <ToastProvider>
      <div className="min-h-screen flex flex-col lg:flex-row">
        {/* Mobile top bar */}
        <header
          className="lg:hidden sticky top-0 z-30 flex items-center justify-between px-4 py-3 border-b"
          style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}
        >
          <Link href="/" className="flex items-center gap-2 font-display font-semibold text-base">
            <Zap className="w-5 h-5" style={{ color: "var(--accent)" }} aria-hidden="true" />
            <span>Theft Watchdog</span>
          </Link>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setPaletteOpen(true)}
              className="p-2 rounded-md border cursor-pointer btn-secondary"
              aria-label="Search meters and pages"
            >
              <Search className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={toggleTheme}
              className="p-2 rounded-md border cursor-pointer btn-secondary"
              aria-label="Toggle theme"
            >
              {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <button
              type="button"
              onClick={() => setMobileOpen(!mobileOpen)}
              aria-expanded={mobileOpen}
              className="p-2 rounded-md border cursor-pointer btn-secondary"
              aria-label="Toggle navigation"
            >
              {mobileOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
            </button>
          </div>
        </header>

        {/* Mobile slide-over backdrop */}
        {mobileOpen ? (
          <div
            className="fixed inset-0 z-40 bg-slate-950/50 backdrop-blur-xs lg:hidden"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
        ) : null}

        {/* Sidebar rail / Mobile slide-over drawer */}
        <aside
          className={`${
            mobileOpen ? "fixed inset-y-0 left-0 w-72 z-50 flex shadow-2xl" : "hidden"
          } lg:flex lg:static lg:w-64 lg:shrink-0 lg:sticky lg:top-0 lg:h-screen border-r flex-col justify-between lg:z-20`}
          style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}
        >
          <div className="p-5 flex flex-col h-full justify-between overflow-y-auto">
            <div>
              <div className="flex items-center justify-between lg:block mb-1">
                <Link href="/" onClick={() => setMobileOpen(false)} className="flex items-center gap-2.5">
                  <div
                    className="w-8 h-8 rounded-lg flex items-center justify-center"
                    style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent)" }}
                  >
                    <Zap className="w-4 h-4" aria-hidden="true" />
                  </div>
                  <div>
                    <div className="font-display font-semibold text-sm leading-tight">Theft Watchdog</div>
                    <div className="text-xs" style={{ color: "var(--text-secondary)" }}>
                      Semi-Supervised ML Console
                    </div>
                  </div>
                </Link>
                <button
                  type="button"
                  onClick={() => setMobileOpen(false)}
                  className="lg:hidden p-1.5 rounded-md border cursor-pointer"
                  style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}
                  aria-label="Close navigation menu"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              <nav className="mt-6 space-y-1" aria-label="Primary navigation">
                {NAV_ITEMS.map((item) => {
                  const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
                  const Icon = item.icon;
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setMobileOpen(false)}
                      aria-current={active ? "page" : undefined}
                      className={`flex items-center justify-between gap-2 px-3 py-2.5 rounded-lg text-sm font-medium ${
                        active ? "" : "nav-item-idle"
                      }`}
                      style={{
                        backgroundColor: active ? "var(--accent-soft)" : undefined,
                        color: active ? "var(--accent)" : undefined,
                      }}
                    >
                      <span className="flex items-center gap-3">
                        <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                        <span>{item.label}</span>
                      </span>
                      {item.badge ? (
                        <span
                          className="px-1.5 py-0.5 rounded text-[10px] font-mono-code font-semibold"
                          style={{
                            backgroundColor: active ? "var(--accent)" : "var(--bg-subtle)",
                            color: active ? "#ffffff" : "var(--text-secondary)",
                          }}
                        >
                          {item.badge}
                        </span>
                      ) : null}
                    </Link>
                  );
                })}
              </nav>
            </div>

            <div className="space-y-3 pt-4 border-t" style={{ borderColor: "var(--border-subtle)" }}>
              <div className="panel-subtle p-3 space-y-2 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium flex items-center gap-1.5">
                    <Activity
                      className="w-3.5 h-3.5"
                      style={{ color: backendStatus.ok ? "var(--signal-low)" : "var(--signal-watch)" }}
                      aria-hidden="true"
                    />
                    {backendStatus.ok ? "Engine live" : "Offline"}
                  </span>
                  {!backendStatus.ok ? (
                    <button
                      type="button"
                      onClick={checkHealthAndCases}
                      disabled={checkingHealth}
                      className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded border text-[10px] font-semibold cursor-pointer btn-secondary"
                    >
                      <RefreshCw className={`w-2.5 h-2.5 ${checkingHealth ? "animate-spin" : ""}`} />
                      Retry
                    </button>
                  ) : (
                    <span
                      className="w-2 h-2 rounded-full"
                      style={{ backgroundColor: "var(--signal-low)" }}
                      aria-hidden="true"
                    />
                  )}
                </div>
                <div className="font-mono-code text-[11px] truncate" style={{ color: "var(--text-secondary)" }}>
                  {backendStatus.model}
                </div>
                <div style={{ color: "var(--text-muted)" }}>
                  {backendStatus.active.toLocaleString()} active meters
                </div>
                {caseSummary ? (
                  <Link
                    href="/queue"
                    onClick={() => setMobileOpen(false)}
                    className="flex items-center justify-between pt-1.5 border-t text-[11px] font-medium hover:underline"
                    style={{ borderColor: "var(--border-subtle)", color: "var(--accent)" }}
                  >
                    <span className="inline-flex items-center gap-1">
                      <ClipboardCheck className="w-3 h-3" aria-hidden="true" />
                      Field pipeline
                    </span>
                    <span className="font-mono-code tabular-nums">
                      {caseSummary.dispatched}D · {caseSummary.confirmed}C
                    </span>
                  </Link>
                ) : null}
              </div>

              <div className="grid grid-cols-2 gap-1.5">
                <a
                  href="/api/report/pdf"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-lg text-xs font-medium btn-secondary"
                >
                  <FileText className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Report PDF</span>
                </a>
                <a
                  href="https://github.com/habdeselam/smart-meter-theft-watchdog"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-lg text-xs font-medium btn-secondary"
                >
                  <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>GitHub</span>
                </a>
              </div>

              <button
                type="button"
                onClick={toggleTheme}
                className="hidden lg:flex w-full items-center justify-between px-3 py-2 rounded-lg text-xs font-medium cursor-pointer btn-secondary"
              >
                <span>{dark ? "Daylight mode" : "Night shift mode"}</span>
                {dark ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
              </button>
            </div>
          </div>
        </aside>

        {/* Main content */}
        <div className="flex-1 min-w-0 flex flex-col">
          {/* Desktop Sticky Operations Topbar */}
          <div
            className="hidden lg:flex items-center justify-between h-13 px-8 border-b sticky top-0 z-10 backdrop-blur-md"
            style={{
              backgroundColor: "var(--hud-bg)",
              borderColor: "var(--border-subtle)",
            }}
          >
            <div className="flex items-center gap-2 text-xs">
              <span style={{ color: "var(--text-muted)" }}>Smart Meter Watchdog</span>
              <span style={{ color: "var(--border-strong)" }}>/</span>
              <span className="font-semibold">{currentNav?.label || "Console"}</span>
            </div>

            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setPaletteOpen(true)}
                className="inline-flex items-center justify-between gap-4 px-3 py-1.5 text-xs rounded-lg border w-64 cursor-pointer btn-secondary"
                style={{ backgroundColor: "var(--bg-surface)" }}
              >
                <span className="inline-flex items-center gap-2" style={{ color: "var(--text-muted)" }}>
                  <Search className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Search CONS_NO or pages...</span>
                </span>
                <kbd
                  className="px-1.5 py-0.5 rounded text-[10px] font-mono-code border"
                  style={{
                    backgroundColor: "var(--bg-subtle)",
                    borderColor: "var(--border-strong)",
                    color: "var(--text-secondary)",
                  }}
                >
                  Ctrl K
                </kbd>
              </button>
              <a
                href="/api/report/pdf"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold border btn-secondary"
              >
                <FileText className="w-3.5 h-3.5" aria-hidden="true" /> Report PDF
              </a>
              <Link
                href="/grid-3d"
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold border btn-secondary"
                style={{
                  backgroundColor: pathname === "/grid-3d" ? "var(--accent-soft)" : undefined,
                  borderColor: pathname === "/grid-3d" ? "var(--accent)" : undefined,
                  color: pathname === "/grid-3d" ? "var(--accent)" : undefined,
                }}
              >
                <Box className="w-3.5 h-3.5" aria-hidden="true" /> 3D Feeder
              </Link>
            </div>
          </div>

          <main className="flex-1 min-w-0">
            <div className="max-w-[1400px] mx-auto px-4 sm:px-6 lg:px-8 py-6">{children}</div>
          </main>
        </div>
      </div>

      <MeterQuickJumpModal
        open={paletteOpen}
        onOpen={() => setPaletteOpen(true)}
        onClose={() => setPaletteOpen(false)}
      />
    </ToastProvider>
  );
}
