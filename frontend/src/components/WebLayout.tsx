import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  Home, TrendingUp, ClipboardList, BarChart2, Bell, Settings,
  Radio, ChevronLeft, ChevronRight, Activity
} from 'lucide-react';
import { useGluco } from '../store/GlucoContext';
import { useAuth } from '../store/AuthContext';
import { BottomNav } from './BottomNav';

interface Props {
  children: React.ReactNode;
}

export const WebLayout: React.FC<Props> = ({ children }) => {
  const navigate = useNavigate();
  const location = useLocation();
  const {
    currentGlucose,
    formatGlucose,
    formatUnitLabel,
    unit,
    setUnit,
    trend,
    status,
    unreadAlertCount,
    deviceConnected,
  } = useGluco();
  const { user } = useAuth();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const navLinks = [
    { label: 'Dashboard', path: '/dashboard', icon: Home, badge: null },
    { label: 'Glucose Monitor', path: '/monitor', icon: Activity, badge: 'Manual' },
    { label: 'Forecast', path: '/forecast', icon: TrendingUp, badge: '60m' },
    { label: 'Insights', path: '/insights', icon: BarChart2, badge: null },
    { label: 'Alerts', path: '/alerts', icon: Bell, badge: unreadAlertCount > 0 ? `${unreadAlertCount}` : null },
    { label: 'Log', path: '/log', icon: ClipboardList, badge: null },
    { label: 'Profile & Settings', path: '/settings', icon: Settings, badge: null },
    { label: 'Connect CGM', path: '/devices', icon: Radio, badge: 'Soon' },
  ];

  const firstName = (user?.full_name || user?.name || 'User').split(' ')[0].toUpperCase();
  const isDashboard = location.pathname === '/dashboard';

  return (
    <div className="min-h-screen bg-[#F5F2E8] text-gluco-black font-body flex flex-col antialiased">
      {/* Desktop & Tablet Top Bar (hidden on mobile <768px) */}
      <header className="hidden md:flex sticky top-0 z-40 bg-[#FAF8F2] border-b-2 border-gluco-black px-5 lg:px-7 py-2.5 items-center justify-between">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/dashboard')}
            className="flex items-center gap-2 group text-left"
          >
            <span className="text-3xl font-display tracking-tight text-gluco-black uppercase leading-none group-hover:text-gluco-blue transition-colors">
              GLUCO<span className="text-xs font-body font-bold align-top ml-0.5">®</span>
            </span>
          </button>
          <span className="px-2.5 py-0.5 bg-gluco-lime text-[11px] font-bold uppercase rounded-lg border-2 border-gluco-black">
            GOOD MORNING {firstName} !
          </span>
        </div>

        {/* Live Glucose Ticker */}
        <div className="flex items-center gap-2.5 px-3.5 py-1.5 bg-white rounded-2xl border-2 border-gluco-black">
          <span className="relative flex h-2.5 w-2.5">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
          </span>
          <span className="text-[11px] font-bold uppercase tracking-wide text-gluco-black/70">
            CGM Live
          </span>
          <div className="flex items-baseline gap-1 pl-1 border-l border-gluco-black/20">
            <span className="text-xl font-display text-gluco-black leading-none">
              {currentGlucose > 0 ? formatGlucose(currentGlucose) : '—'}
            </span>
            <span className="text-[11px] font-bold text-gluco-black/60">
              {formatUnitLabel()}
            </span>
          </div>
          <span
            className={`px-2 py-0.5 rounded-md border border-gluco-black text-[10px] font-extrabold uppercase ${
              status === 'in_range'
                ? 'bg-gluco-lime text-gluco-black'
                : status === 'high'
                ? 'bg-gluco-pink text-white'
                : 'bg-gluco-blue-soft text-gluco-black'
            }`}
          >
            {trend.toUpperCase()}
          </span>
        </div>

        {/* Right Controls */}
        <div className="flex items-center gap-2">
          <button
            onClick={() => setUnit(unit === 'mg/dL' ? 'mmol/L' : 'mg/dL')}
            className="px-2.5 py-1.5 bg-white hover:bg-[#FAF8F2] rounded-xl border-2 border-gluco-black text-xs font-mono font-bold transition-colors"
            title="Switch glucose units"
          >
            {unit}
          </button>

          <button
            onClick={() => navigate('/alerts')}
            className="relative p-2 bg-white hover:bg-[#FAF8F2] rounded-xl border-2 border-gluco-black transition-colors"
            title="Alerts"
          >
            <Bell className="w-4 h-4 text-gluco-black stroke-[2.2]" />
            {unreadAlertCount > 0 && (
              <span className="absolute -top-1.5 -right-1.5 w-4 h-4 bg-gluco-pink text-white text-[9px] font-extrabold rounded-full border border-gluco-black flex items-center justify-center">
                {unreadAlertCount}
              </span>
            )}
          </button>

          <button
            onClick={() => navigate('/settings')}
            className="flex items-center gap-2 pl-2 pr-3 py-1 bg-gluco-blue text-white rounded-xl border-2 border-gluco-black hover:opacity-95 transition-opacity"
          >
            <div className="w-5 h-5 rounded-md bg-white flex items-center justify-center text-gluco-black font-display text-xs">
              {firstName.charAt(0)}
            </div>
            <span className="font-bold text-xs uppercase tracking-wide">
              {firstName}
            </span>
          </button>
        </div>
      </header>

      {/* Mobile Compact Top Header (<768px) */}
      <header className="md:hidden sticky top-0 z-40 bg-[#F5F2E8]/95 backdrop-blur-sm px-4 py-3 flex items-center justify-between border-b border-gluco-black/10">
        <button
          onClick={() => navigate('/dashboard')}
          className="text-3xl font-display tracking-tight text-gluco-black uppercase leading-none"
        >
          GLUCO
        </button>

        {isDashboard ? (
          <div className="flex items-center gap-2">
            <button
              onClick={() => navigate('/monitor')}
              className="px-2.5 py-1.5 bg-gluco-lime rounded-xl border-2 border-gluco-black text-[11px] font-extrabold uppercase text-gluco-black"
            >
              + Manual
            </button>
            <button
              onClick={() => navigate('/settings')}
              className="px-3 py-1.5 bg-gluco-blue-soft rounded-xl border-2 border-gluco-black text-[11px] font-extrabold uppercase tracking-wide text-gluco-black leading-tight text-left"
            >
              GOOD MORNING {firstName} !
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <button
              onClick={() => navigate('/alerts')}
              className={`relative p-2 rounded-xl border-2 border-gluco-black ${
                location.pathname === '/alerts' ? 'bg-gluco-pink text-white' : 'bg-white text-gluco-black'
              }`}
              title="Alerts"
            >
              <Bell className="w-4 h-4 stroke-[2.2]" />
              {unreadAlertCount > 0 && (
                <span className="absolute -top-1.5 -right-1.5 w-4 h-4 bg-gluco-pink text-white text-[9px] font-extrabold rounded-full border border-gluco-black flex items-center justify-center">
                  {unreadAlertCount}
                </span>
              )}
            </button>
            <button
              onClick={() => navigate('/settings')}
              className={`p-2 rounded-xl border-2 border-gluco-black ${
                location.pathname === '/settings' ? 'bg-gluco-black text-white' : 'bg-white text-gluco-black'
              }`}
              title="Profile & Settings"
            >
              <Settings className="w-4 h-4 stroke-[2.2]" />
            </button>
          </div>
        )}
      </header>

      {/* Main Body with Responsive Sidebar (Tablet + Desktop) */}
      <div className="flex-1 flex w-full max-w-[1600px] mx-auto">
        {/* Tablet (collapsible/compact) & Desktop (persistent) Left Sidebar */}
        <aside
          className={`hidden md:flex flex-col shrink-0 bg-[#FAF8F2] border-r-2 border-gluco-black transition-all duration-200 select-none ${
            sidebarCollapsed ? 'w-20 p-3' : 'w-20 lg:w-60 p-3 lg:p-4'
          }`}
        >
          <div className="hidden lg:flex items-center justify-between px-2 pb-2">
            {!sidebarCollapsed && (
              <span className="text-[11px] font-extrabold uppercase tracking-widest text-gluco-black/50">
                Navigation
              </span>
            )}
            <button
              onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
              className="p-1 rounded-lg border border-gluco-black/30 hover:border-gluco-black bg-white text-gluco-black ml-auto"
              title={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {sidebarCollapsed ? <ChevronRight className="w-3.5 h-3.5" /> : <ChevronLeft className="w-3.5 h-3.5" />}
            </button>
          </div>

          <nav className="space-y-1.5 flex-1">
            {navLinks.map((item) => {
              const isActive = location.pathname === item.path;
              const Icon = item.icon;

              return (
                <button
                  key={item.path}
                  onClick={() => navigate(item.path)}
                  title={item.label}
                  className={`w-full px-3 py-2.5 rounded-2xl border-2 flex items-center justify-center lg:justify-between text-left transition-all ${
                    isActive
                      ? 'bg-gluco-lime border-gluco-black font-bold text-gluco-black'
                      : 'border-transparent hover:border-gluco-black hover:bg-white text-gluco-black/80 hover:text-gluco-black'
                  } ${sidebarCollapsed ? '!justify-center' : ''}`}
                >
                  <div className="flex items-center gap-3">
                    <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'stroke-[2.5]' : 'stroke-2'}`} />
                    {!sidebarCollapsed && (
                      <span className="hidden lg:inline font-display text-base uppercase tracking-wide">
                        {item.label}
                      </span>
                    )}
                  </div>

                  {!sidebarCollapsed && item.badge && (
                    <span
                      className={`hidden lg:inline-block px-2 py-0.5 rounded-md text-[10px] font-extrabold uppercase border border-gluco-black ${
                        isActive ? 'bg-white text-gluco-black' : 'bg-gluco-yellow text-gluco-black'
                      }`}
                    >
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          {/* Quick AI Model Card (Desktop expanded only) */}
          {!sidebarCollapsed && (
            <div className="hidden lg:block pt-4">
              <div className="bg-white rounded-2xl p-3.5 border-2 border-gluco-black space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-display text-xs uppercase text-gluco-blue">
                    AI Predictor
                  </span>
                  <span className="text-[10px] font-bold text-gluco-black/60">TFT-Aligned</span>
                </div>
                <p className="text-[11px] font-medium text-gluco-black/75 leading-snug">
                  60-min multi-horizon quantile glucose forecasting.
                </p>
                <button
                  onClick={() => navigate('/forecast')}
                  className="w-full py-1.5 bg-gluco-black text-white rounded-xl text-xs font-bold uppercase tracking-wider hover:bg-zinc-800 transition-colors"
                >
                  Open Forecast
                </button>
              </div>
            </div>
          )}
        </aside>

        {/* Primary Main Content Area */}
        <main className="flex-1 min-w-0 px-4 pt-3 pb-24 md:p-6 lg:p-8 overflow-y-auto">
          <div className="max-w-6xl mx-auto">
            {children}
          </div>
        </main>
      </div>

      {/* Mobile 5-Item Bottom Navigation (<768px only) */}
      <BottomNav fixed />
    </div>
  );
};
