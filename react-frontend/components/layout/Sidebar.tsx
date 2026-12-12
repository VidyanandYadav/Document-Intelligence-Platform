"use client";
import { useRouter, usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { api, User } from "@/lib/api";
import {
  MessageSquare, FolderOpen, FileText,
  GitCompare, History, Users, LogOut, Brain,
} from "lucide-react";
import { cn } from "@/lib/utils";

const NAV = [
  { label: "Ask Questions",  href: "/dashboard/chat",       icon: MessageSquare },
  { label: "Workspaces",     href: "/dashboard/workspaces", icon: FolderOpen },
  { label: "Documents",      href: "/dashboard/documents",  icon: FileText },
  { label: "Compare Docs",   href: "/dashboard/compare",    icon: GitCompare },
  { label: "History",        href: "/dashboard/history",    icon: History },
];

export function Sidebar() {
  const router   = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [online, setOnline] = useState(false);

  useEffect(() => {
    api.me().then(setUser).catch(() => {});
    api.health().then(h => setOnline(h.status === "healthy")).catch(() => {});
  }, []);

  const logout = () => {
    localStorage.removeItem("ekis_token");
    router.push("/login");
  };

  const roleColor: Record<string, string> = {
    admin:   "text-red-400 bg-red-500/10 border-red-500/20",
    manager: "text-amber-400 bg-amber-500/10 border-amber-500/20",
    viewer:  "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
  };

  return (
    <aside className="w-64 h-screen flex flex-col bg-[#0d1117] border-r border-gray-800 fixed left-0 top-0 z-40">
      {/* Brand */}
      <div className="flex items-center gap-3 px-5 py-5 border-b border-gray-800">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-600 to-indigo-800 flex items-center justify-center shadow-lg shadow-indigo-500/25">
          <Brain className="w-5 h-5 text-white" />
        </div>
        <div>
          <div className="font-bold text-white text-lg leading-none">EKIS</div>
          <div className="text-[10px] text-indigo-400 font-semibold tracking-widest uppercase mt-0.5">
            Knowledge Intelligence
          </div>
        </div>
      </div>

      {/* User card */}
      {user && (
        <div className="mx-3 mt-4 p-3 rounded-xl bg-indigo-500/8 border border-indigo-500/15">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-white font-bold text-sm">
              {user.full_name[0].toUpperCase()}
            </div>
            <div className="min-w-0">
              <div className="text-sm font-semibold text-gray-100 truncate">{user.full_name}</div>
              <div className="text-xs text-gray-500 truncate">{user.email}</div>
            </div>
          </div>
          <span className={cn(
            "mt-2 inline-flex text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full border",
            roleColor[user.role] || roleColor.viewer
          )}>
            {user.role}
          </span>
        </div>
      )}

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        <p className="text-[10px] font-semibold text-gray-600 uppercase tracking-widest px-2 mb-3">
          Navigation
        </p>
        {NAV.map(({ label, href, icon: Icon }) => {
          const active = pathname === href || pathname.startsWith(href + "/");
          return (
            <button
              key={href}
              onClick={() => router.push(href)}
              className={cn(
                "w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150",
                active
                  ? "bg-indigo-600/20 text-indigo-300 border border-indigo-500/25 shadow-sm"
                  : "text-gray-400 hover:bg-gray-800/60 hover:text-gray-200 border border-transparent"
              )}
            >
              <Icon className={cn("w-4 h-4", active ? "text-indigo-400" : "")} />
              {label}
              {active && (
                <div className="ml-auto w-1.5 h-1.5 rounded-full bg-indigo-400" />
              )}
            </button>
          );
        })}

        {user?.role === "admin" && (
          <button
            onClick={() => router.push("/dashboard/users")}
            className={cn(
              "w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150",
              pathname === "/dashboard/users"
                ? "bg-indigo-600/20 text-indigo-300 border border-indigo-500/25"
                : "text-gray-400 hover:bg-gray-800/60 hover:text-gray-200 border border-transparent"
            )}
          >
            <Users className="w-4 h-4" />
            Users
          </button>
        )}
      </nav>

      {/* Footer */}
      <div className="px-3 pb-4 space-y-2">
        {/* Health */}
        <div className="flex items-center gap-2 px-3 py-2">
          <div className={cn(
            "w-2 h-2 rounded-full",
            online ? "bg-emerald-400 shadow-[0_0_6px_#10b981]" : "bg-red-400"
          )} />
          <span className={cn("text-xs font-semibold", online ? "text-emerald-400" : "text-red-400")}>
            {online ? "API Online" : "API Offline"}
          </span>
        </div>
        <button
          onClick={logout}
          className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-gray-500 hover:text-red-400 hover:bg-red-500/8 border border-transparent hover:border-red-500/15 transition-all"
        >
          <LogOut className="w-4 h-4" />
          Sign Out
        </button>
      </div>
    </aside>
  );
}
