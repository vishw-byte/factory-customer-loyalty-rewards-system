import React from 'react';
import { Outlet, Link } from 'react-router-dom';
import { LayoutDashboard, Package, Boxes, Users, Gift, ShieldAlert } from 'lucide-react';

export const AdminLayout: React.FC = () => {
  return (
    <div className="flex h-screen bg-slate-900 text-slate-100">
      {/* Sidebar */}
      <aside className="w-64 bg-slate-950 border-r border-slate-800 flex flex-col">
        <div className="p-5 border-b border-slate-800">
          <h1 className="text-lg font-bold text-blue-500 tracking-tight">Factory Rewards</h1>
          <p className="text-xs text-slate-400 mt-0.5">Admin Management Console</p>
        </div>

        <nav className="flex-1 p-4 space-y-1">
          <Link
            to="/"
            className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium bg-blue-600/10 text-blue-400 hover:bg-blue-600/20 transition-colors"
          >
            <LayoutDashboard size={18} />
            <span>Dashboard</span>
          </Link>
          <div className="pt-4 pb-2 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wider">
            Management
          </div>
          <div className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 cursor-not-allowed opacity-60">
            <Package size={18} />
            <span>Products</span>
          </div>
          <div className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 cursor-not-allowed opacity-60">
            <Boxes size={18} />
            <span>Batches</span>
          </div>
          <div className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 cursor-not-allowed opacity-60">
            <Users size={18} />
            <span>Customers</span>
          </div>
          <div className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 cursor-not-allowed opacity-60">
            <Gift size={18} />
            <span>Rewards</span>
          </div>
          <div className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 cursor-not-allowed opacity-60">
            <ShieldAlert size={18} />
            <span>Fraud Monitor</span>
          </div>
        </nav>

        <div className="p-4 border-t border-slate-800 text-xs text-slate-500">
          Phase 1 Repository Foundation
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 overflow-auto bg-slate-900">
        <header className="h-16 border-b border-slate-800 px-8 flex items-center justify-between">
          <div className="text-sm text-slate-400">
            Factory Loyalty Rewards &bull; Administrative Dashboard
          </div>
          <div className="flex items-center gap-3">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse"></span>
            <span className="text-xs text-slate-300 font-medium">System Ready</span>
          </div>
        </header>

        <div className="p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
};
