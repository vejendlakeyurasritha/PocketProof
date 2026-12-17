import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  CheckSquare,
  CopyCheck,
  FileText,
  FolderKanban,
  Home,
  Lock,
  Menu,
  Search,
  Settings,
  Star,
  UploadCloud,
  X,
} from 'lucide-react';
import { PocketProofLogo } from '../components/common/Logo';
import { useLocale } from '../hooks/useLocale';
import type { UILanguage } from '../types';

export const AppLayout: React.FC = () => {
  const { lang, setLang, t } = useLocale();
  const [moreOpen, setMoreOpen] = useState(false);
  const navigate = useNavigate();

  const desktopNav = [
    { to: '/', label: t.nav.home, icon: Home },
    { to: '/documents', label: t.nav.documents, icon: FileText },
    { to: '/upload', label: t.nav.upload, icon: UploadCloud },
    { to: '/collections', label: t.nav.collections, icon: FolderKanban },
    { to: '/readiness', label: t.nav.readiness, icon: CheckSquare },
    { to: '/health', label: t.nav.health, icon: Activity },
    { to: '/duplicates', label: t.nav.duplicates, icon: CopyCheck },
    { to: '/favourites', label: t.nav.favourites, icon: Star },
    { to: '/evaluation', label: t.nav.evaluation, icon: BarChart3 },
    { to: '/settings', label: t.nav.settings, icon: Settings },
  ];

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors ${
      isActive
        ? 'bg-[#EEF2FF] text-[#4F46E5]'
        : 'text-[#64748B] hover:bg-slate-100 hover:text-[#111827]'
    }`;

  return (
    <div className="min-h-screen flex flex-col bg-[#F7F8FC] text-[#111827]">
      {/* Top Bar */}
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-[#E2E8F0]">
        <div className="max-w-[1440px] mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <button
            type="button"
            onClick={() => navigate('/')}
            className="flex items-center gap-3 text-left focus:outline-none"
          >
            <PocketProofLogo className="w-9 h-9 shrink-0" />
            <div>
              <div className="font-bold text-base tracking-tight text-[#111827] leading-tight">
                {t.appName}
              </div>
              <div className="text-[11px] text-[#64748B] hidden sm:block">{t.tagline}</div>
            </div>
          </button>

          <div className="flex items-center gap-2 sm:gap-3">
            <div className="hidden md:flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs font-medium">
              <Lock className="w-3.5 h-3.5" />
              <span>{t.privacyLocalFirst}</span>
            </div>

            <select
              aria-label="Interface language"
              value={lang}
              onChange={(e) => setLang(e.target.value as UILanguage)}
              className="px-2.5 py-1.5 rounded-xl border border-[#E2E8F0] bg-white text-xs sm:text-sm font-medium text-[#111827] focus:outline-none focus:ring-2 focus:ring-[#4F46E5]"
            >
              <option value="en">English</option>
              <option value="te">తెలుగు (Telugu)</option>
              <option value="hi">हिन्दी (Hindi)</option>
            </select>

            <NavLink
              to="/settings"
              className="p-2 rounded-xl border border-[#E2E8F0] text-[#64748B] hover:text-[#111827] hover:bg-slate-50"
              aria-label={t.nav.settings}
            >
              <Settings className="w-4 h-4" />
            </NavLink>
          </div>
        </div>
      </header>

      <div className="flex-1 max-w-[1440px] w-full mx-auto flex">
        {/* Desktop Sidebar */}
        <aside className="hidden lg:flex lg:flex-col w-60 shrink-0 border-r border-[#E2E8F0] bg-white/70 px-3 py-5 gap-1">
          {desktopNav.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink key={item.to} to={item.to} end={item.to === '/'} className={linkClass}>
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </aside>

        {/* Main Content */}
        <main className="flex-1 min-w-0 px-4 sm:px-6 lg:px-8 py-6 pb-24 lg:pb-10">
          <Outlet />
        </main>
      </div>

      {/* Mobile Bottom Navigation (5 items) */}
      <nav className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-white border-t border-[#E2E8F0] px-2 py-1.5 flex items-center justify-around">
        <NavLink
          to="/"
          end
          className={({ isActive }) =>
            `flex flex-col items-center gap-0.5 px-2 py-1 text-[11px] font-medium ${
              isActive ? 'text-[#4F46E5]' : 'text-[#64748B]'
            }`
          }
        >
          <Home className="w-5 h-5" />
          <span>{t.nav.home}</span>
        </NavLink>
        <NavLink
          to="/search"
          className={({ isActive }) =>
            `flex flex-col items-center gap-0.5 px-2 py-1 text-[11px] font-medium ${
              isActive ? 'text-[#4F46E5]' : 'text-[#64748B]'
            }`
          }
        >
          <Search className="w-5 h-5" />
          <span>{t.nav.search}</span>
        </NavLink>
        <NavLink
          to="/upload"
          className={({ isActive }) =>
            `flex flex-col items-center gap-0.5 px-2 py-1 text-[11px] font-medium ${
              isActive ? 'text-[#4F46E5]' : 'text-[#64748B]'
            }`
          }
        >
          <UploadCloud className="w-5 h-5" />
          <span>{t.nav.upload}</span>
        </NavLink>
        <NavLink
          to="/documents"
          className={({ isActive }) =>
            `flex flex-col items-center gap-0.5 px-2 py-1 text-[11px] font-medium ${
              isActive ? 'text-[#4F46E5]' : 'text-[#64748B]'
            }`
          }
        >
          <FileText className="w-5 h-5" />
          <span>{t.nav.documents}</span>
        </NavLink>
        <button
          type="button"
          onClick={() => setMoreOpen(true)}
          className="flex flex-col items-center gap-0.5 px-2 py-1 text-[11px] font-medium text-[#64748B]"
        >
          <Menu className="w-5 h-5" />
          <span>{t.nav.more}</span>
        </button>
      </nav>

      {/* Mobile More Drawer */}
      {moreOpen && (
        <div className="lg:hidden fixed inset-0 z-40 bg-black/30 flex justify-end" onClick={() => setMoreOpen(false)}>
          <div
            className="w-72 bg-white h-full p-5 flex flex-col gap-2 shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between pb-3 border-b border-[#E2E8F0]">
              <span className="font-semibold text-sm">{t.nav.more}</span>
              <button type="button" onClick={() => setMoreOpen(false)} className="p-1 rounded-lg hover:bg-slate-100">
                <X className="w-5 h-5" />
              </button>
            </div>
            {desktopNav.slice(3).map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setMoreOpen(false)}
                  className={linkClass}
                >
                  <Icon className="w-4 h-4" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
