import React from "react";
import { LogOut } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { RathinamLogo } from "./RathinamLogo";

export function BrandBackground({ children }) {
  return (
    <div className="relative min-h-screen bg-slate-50 overflow-x-hidden">
      {/* Light tiled "Rathinam College" pattern */}
      <div className="pointer-events-none fixed inset-0 rathinam-tiled-bg z-0" />
      {/* Large centered logo watermark at 6% opacity (within 5-8%) */}
      <div className="pointer-events-none fixed inset-0 flex items-center justify-center z-0">
        <RathinamLogo className="w-[340px] h-[340px] sm:w-[440px] sm:h-[440px] opacity-[0.06]" watermark />
      </div>
      <div className="relative z-10 min-h-screen flex flex-col">{children}</div>
    </div>
  );
}

export function BrandLayout({ navItems = [], activeTab, onTabChange, children }) {
  const { user, logout } = useAuth();

  return (
    <BrandBackground>
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-teal-100 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <RathinamLogo className="w-10 h-10 shrink-0" />
            <div>
              <div className="flex items-center gap-2 flex-wrap">
                <span className="text-lg font-bold tracking-tight text-slate-900">NalVazhi</span>
                <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-teal-50 text-teal-700 border border-teal-200">
                  Rathinam College
                </span>
              </div>
              <p className="text-xs text-slate-500">Spot early, support always.</p>
            </div>
          </div>

          <div className="flex items-center gap-2 sm:gap-4 flex-wrap">
            {navItems.length > 0 && (
              <nav className="flex items-center gap-1 bg-slate-100 p-1 rounded-lg">
                {navItems.map((item) => {
                  const Icon = item.icon;
                  const active = activeTab === item.id;
                  return (
                    <button
                      key={item.id}
                      onClick={() => onTabChange(item.id)}
                      className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs sm:text-sm font-medium transition ${
                        active
                          ? "bg-white text-teal-700 shadow-sm"
                          : "text-slate-600 hover:text-slate-900"
                      }`}
                    >
                      {Icon && <Icon className="w-4 h-4" />}
                      {item.label}
                    </button>
                  );
                })}
              </nav>
            )}

            {user && (
              <div className="flex items-center gap-2.5 pl-2 border-l border-slate-200">
                <div className="text-right hidden sm:block">
                  <div className="text-xs font-semibold text-slate-800">{user.full_name}</div>
                  <div className="text-[11px] uppercase tracking-wide text-teal-700">{user.role}</div>
                </div>
                <button
                  onClick={logout}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:text-rose-600 hover:bg-rose-50 rounded-lg border border-slate-200 transition"
                  title="Sign out"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  <span className="hidden sm:inline">Sign Out</span>
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">
        {children}
      </main>
    </BrandBackground>
  );
}
