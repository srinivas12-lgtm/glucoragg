import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Wifi, Battery, Maximize2, Minimize2, Bell, RefreshCw, Layers } from 'lucide-react';
import { useGluco } from '../store/GlucoContext';

interface Props {
  children: React.ReactNode;
  showNav?: boolean;
}

export const MobileFrame: React.FC<Props> = ({ children, showNav = true }) => {
  const navigate = useNavigate();
  const location = useLocation();
  const { unit, setUnit, simulateNewReading, unreadAlertCount } = useGluco();
  const [isFullView, setIsFullView] = useState(false);
  const [showScreenPicker, setShowScreenPicker] = useState(false);

  const screens = [
    { num: '01', title: 'Splash', path: '/' },
    { num: '02', title: 'Onboarding', path: '/onboarding' },
    { num: '03', title: 'Connect Device', path: '/connect-cgm' },
    { num: '04', title: 'Home / Dashboard', path: '/dashboard' },
    { num: '05', title: 'Forecast', path: '/forecast' },
    { num: '06', title: 'Insights', path: '/insights' },
    { num: '07', title: 'Alerts', path: '/alerts' },
    { num: '08', title: 'Log Meals & Activity', path: '/log' },
    { num: '09', title: 'AI Coach', path: '/coach' },
    { num: '10', title: 'Learn / Education', path: '/learn' },
    { num: '11', title: 'Profile', path: '/profile' },
    { num: '12', title: 'Settings', path: '/settings' },
  ];

  return (
    <div className="min-h-screen bg-[#E5DFCE] text-gluco-black flex flex-col items-center justify-start p-0 md:p-6 font-body">
      {/* Top Floating Control Bar (Desktop Only) */}
      <header className="hidden md:flex items-center justify-between w-full max-w-[480px] mb-3 px-4 py-2 bg-white/90 backdrop-blur rounded-2xl border-2 border-gluco-black shadow-brutal-sm text-xs font-semibold">
        <div className="flex items-center gap-2">
          <span className="font-display text-sm tracking-wider font-bold">GLUCO DEV CONTROLS</span>
          <button
            onClick={() => setShowScreenPicker(!showScreenPicker)}
            className="flex items-center gap-1 px-2.5 py-1 bg-gluco-yellow rounded-lg border border-gluco-black hover:bg-yellow-300 font-bold"
          >
            <Layers className="w-3.5 h-3.5" />
            <span>12 Screens</span>
          </button>
        </div>

        <div className="flex items-center gap-2">
          {/* Unit Toggle */}
          <button
            onClick={() => setUnit(unit === 'mg/dL' ? 'mmol/L' : 'mg/dL')}
            className="px-2 py-0.5 bg-gluco-lime rounded-md border border-gluco-black font-mono font-bold hover:opacity-90"
            title="Toggle Glucose Unit"
          >
            {unit}
          </button>

          {/* Simulate CGM reading */}
          <button
            onClick={() => simulateNewReading()}
            className="p-1.5 bg-gluco-blue-light hover:bg-blue-200 rounded-md border border-gluco-black"
            title="Simulate Instant CGM Reading"
          >
            <RefreshCw className="w-3.5 h-3.5 text-gluco-black" />
          </button>

          {/* Alerts shortcut */}
          <button
            onClick={() => navigate('/alerts')}
            className="relative p-1.5 bg-white hover:bg-zinc-100 rounded-md border border-gluco-black"
            title="View Alerts"
          >
            <Bell className="w-3.5 h-3.5 text-gluco-black" />
            {unreadAlertCount > 0 && (
              <span className="absolute -top-1 -right-1 w-2.5 h-2.5 bg-gluco-pink rounded-full border border-black" />
            )}
          </button>

          {/* Expand toggle */}
          <button
            onClick={() => setIsFullView(!isFullView)}
            className="p-1.5 bg-zinc-100 hover:bg-zinc-200 rounded-md border border-gluco-black"
            title="Toggle Mobile Chassis / Full View"
          >
            {isFullView ? <Minimize2 className="w-3.5 h-3.5" /> : <Maximize2 className="w-3.5 h-3.5" />}
          </button>
        </div>
      </header>

      {/* Screen Quick Selector Dropdown */}
      {showScreenPicker && (
        <div className="hidden md:grid grid-cols-3 gap-2 w-full max-w-[480px] p-3 mb-3 bg-white rounded-2xl border-2 border-gluco-black shadow-brutal text-xs z-50 animate-in fade-in zoom-in-95">
          {screens.map((s) => (
            <button
              key={s.num}
              onClick={() => {
                navigate(s.path);
                setShowScreenPicker(false);
              }}
              className={`p-2 text-left rounded-xl border transition-all ${
                location.pathname === s.path
                  ? 'bg-gluco-lime border-gluco-black font-bold shadow-brutal-sm'
                  : 'bg-zinc-50 border-zinc-200 hover:border-gluco-black'
              }`}
            >
              <div className="text-[10px] font-display text-zinc-500 font-bold">{s.num}</div>
              <div className="truncate font-semibold">{s.title}</div>
            </button>
          ))}
        </div>
      )}

      {/* Phone Chassis Container */}
      <div
        className={`w-full transition-all duration-300 relative flex flex-col bg-[#F7F4EB] overflow-hidden ${
          isFullView
            ? 'max-w-2xl min-h-[90vh] rounded-3xl border-3 border-gluco-black shadow-brutal-lg'
            : 'max-w-[410px] min-h-screen md:min-h-[844px] md:max-h-[880px] rounded-none md:rounded-[44px] border-0 md:border-[3.5px] border-gluco-black md:shadow-[0_25px_60px_-15px_rgba(0,0,0,0.3),6px_6px_0px_#0F0F11]'
        }`}
      >
        {/* iOS Status Bar (9:41, Cellular, WiFi, Battery) */}
        <div className="w-full pt-3 px-6 pb-1 flex items-center justify-between text-xs font-semibold select-none z-30">
          <span className="font-bold tracking-tight">9:41</span>

          {/* Dynamic Island / Speaker Pill */}
          <div className="hidden md:block w-24 h-4 bg-gluco-black rounded-full" />

          <div className="flex items-center gap-1.5 text-gluco-black">
            <div className="flex items-end gap-0.5 h-3">
              <span className="w-0.5 h-1 bg-gluco-black rounded-full" />
              <span className="w-0.5 h-1.5 bg-gluco-black rounded-full" />
              <span className="w-0.5 h-2 bg-gluco-black rounded-full" />
              <span className="w-0.5 h-2.5 bg-gluco-black rounded-full" />
            </div>
            <Wifi className="w-3.5 h-3.5 stroke-[2.5]" />
            <Battery className="w-4 h-4 stroke-[2.5]" />
          </div>
        </div>

        {/* Content Container with custom scrollbar */}
        <main className="flex-1 overflow-y-auto overflow-x-hidden flex flex-col bg-[#F7F4EB]">
          {children}
        </main>

        {/* Home Indicator Bar at the bottom of the iPhone */}
        <div className="w-full flex justify-center py-1.5 bg-transparent select-none pointer-events-none">
          <div className="w-32 h-1 bg-gluco-black/30 rounded-full" />
        </div>
      </div>
    </div>
  );
};
