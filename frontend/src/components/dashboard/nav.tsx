"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { api } from "@/lib/api-client";
import { FolderOpen, Database, Sparkles, LogOut, ShieldAlert } from "lucide-react";
import { motion } from "framer-motion";

export default function DashboardNav() {
  const [user, setUser] = useState<any>(null);
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    const fetchUser = async () => {
      try {
        const userData = await api.auth.getMe();
        setUser(userData);
      } catch (err) {
        api.auth.logout();
        router.push("/login");
      }
    };
    fetchUser();
  }, [router]);

  const handleLogout = () => {
    api.auth.logout();
    router.push("/login");
  };

  const navItems = [
    { name: "RFP Documents", path: "/dashboard", icon: FolderOpen },
    { name: "Knowledge Library", path: "/dashboard/knowledge", icon: Database }
  ];

  return (
    <aside className="w-64 bg-black border-r border-slate-900 flex flex-col justify-between shrink-0 h-screen sticky top-0 font-sans">
      <div className="flex flex-col">
        {/* Brand Header */}
        <div className="h-16 px-6 border-b border-slate-900 flex items-center">
          <Link href="/dashboard" className="flex items-center space-x-2.5">
            <div className="w-7 h-7 bg-gradient-to-tr from-indigo-500 to-fuchsia-500 rounded-lg flex items-center justify-center shadow-lg shadow-indigo-500/10 border border-indigo-400/25">
              <Sparkles className="w-3.5 h-3.5 text-white" />
            </div>
            <span className="font-bold text-sm tracking-tight text-white flex items-center gap-1">
              BidForge <span className="bg-gradient-to-r from-indigo-400 to-fuchsia-400 bg-clip-text text-transparent text-[10px] font-semibold uppercase tracking-wider">AI</span>
            </span>
          </Link>
        </div>

        {/* Navigation links */}
        <nav className="p-4 space-y-1 mt-6">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = pathname === item.path;
            return (
              <Link
                key={item.path}
                href={item.path}
                className={`relative flex items-center space-x-3 px-3.5 py-2.5 rounded-lg text-xs font-semibold transition-all ${
                  isActive
                    ? "bg-slate-950 text-white border-l border-indigo-500 shadow-inner"
                    : "text-slate-400 hover:bg-slate-950/40 hover:text-white"
                }`}
              >
                <Icon className={`w-4 h-4 ${isActive ? "text-indigo-450" : "text-slate-500"}`} />
                <span>{item.name}</span>
              </Link>
            );
          })}
        </nav>
      </div>

      {/* User profile footer */}
      {user && (
        <div className="p-4 border-t border-slate-900 bg-slate-950/20">
          <div className="flex items-center justify-between gap-3">
            <div className="min-w-0 flex-1">
              <p className="text-xs font-bold text-white truncate leading-none mb-1">{user.full_name}</p>
              <p className="text-[10px] text-slate-550 truncate font-mono">{user.organization_name || "Personal"}</p>
            </div>
            <button
              onClick={handleLogout}
              className="text-slate-500 hover:text-red-400 transition-colors p-2 rounded-md hover:bg-slate-950/60 shrink-0 cursor-pointer"
              title="Logout"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </aside>
  );
}
