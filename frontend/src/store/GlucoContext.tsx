import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { GlucoseUnit, GlucoseTrend, GlucoseStatus, DashboardData } from '../types';
import { dashboardApi, settingsApi } from '../api/services';
import { useAuth } from './AuthContext';

interface GlucoContextType {
  currentGlucose: number;
  unit: GlucoseUnit;
  trend: GlucoseTrend;
  status: GlucoseStatus;
  deviceConnected: boolean;
  unreadAlertCount: number;
  dashboardData: DashboardData | null;
  isLoading: boolean;
  setUnit: (unit: GlucoseUnit) => void;
  formatGlucose: (mgDlValue: number) => string;
  formatUnitLabel: () => string;
  refreshDashboard: () => Promise<void>;
  simulateNewReading: (val?: number) => void;
}

const GlucoContext = createContext<GlucoContextType | undefined>(undefined);

export const GlucoProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, user } = useAuth();
  const [currentGlucose, setCurrentGlucose] = useState<number>(0);
  const [unit, setUnitState] = useState<GlucoseUnit>('mg/dL');
  const [trend, setTrend] = useState<GlucoseTrend>('stable');
  const [status, setStatus] = useState<GlucoseStatus>('in_range');
  const [deviceConnected, setDeviceConnected] = useState<boolean>(false);
  const [unreadAlertCount, setUnreadAlertCount] = useState<number>(0);
  const [dashboardData, setDashboardData] = useState<DashboardData | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const formatGlucose = useCallback((mgDlValue: number): string => {
    if (unit === 'mmol/L') {
      return (mgDlValue / 18.018).toFixed(1);
    }
    return Math.round(mgDlValue).toString();
  }, [unit]);

  const formatUnitLabel = useCallback((): string => {
    return unit;
  }, [unit]);

  const setUnit = async (newUnit: GlucoseUnit) => {
    setUnitState(newUnit);
    try {
      await settingsApi.updateSettings({ unit: newUnit });
    } catch (e) {
      // offline fallback
    }
  };

  const refreshDashboard = useCallback(async () => {
    if (!isAuthenticated) {
      setDashboardData(null);
      setCurrentGlucose(0);
      setDeviceConnected(false);
      setUnreadAlertCount(0);
      setIsLoading(false);
      return;
    }
    try {
      const data = await dashboardApi.getDashboard();
      setDashboardData(data);
      setCurrentGlucose(data.current_glucose);
      setTrend(data.trend);
      setStatus(data.status);
      setDeviceConnected(data.cgm_status.toLowerCase().includes('connected'));
      const unread = data.recent_alerts.filter(a => !a.is_read).length;
      setUnreadAlertCount(unread);
    } catch (err) {
      console.warn('Backend dashboard unavailable, maintaining client demo state:', err);
    } finally {
      setIsLoading(false);
    }
  }, [isAuthenticated]);

  // Initial load and re-fetch on user change / logout
  useEffect(() => {
    if (isAuthenticated) {
      refreshDashboard();
    } else {
      setDashboardData(null);
      setCurrentGlucose(0);
      setDeviceConnected(false);
      setUnreadAlertCount(0);
      setIsLoading(false);
    }
  }, [isAuthenticated, user?.id, refreshDashboard]);

  // WebSocket real-time connection
  useEffect(() => {
    const wsUrl = (import.meta.env.VITE_API_URL || 'http://localhost:8000')
      .replace(/^http/, 'ws') + '/ws/glucose';

    let socket: WebSocket | null = null;
    let reconnectTimer: any = null;

    const connectWebSocket = () => {
      try {
        socket = new WebSocket(wsUrl);

        socket.onopen = () => {
          // Connected
        };

        socket.onmessage = (event) => {
          try {
            const msg = JSON.parse(event.data);
            if (msg.type === 'GLUCOSE_UPDATE' && msg.data) {
              setCurrentGlucose(msg.data.value);
              setTrend(msg.data.trend);
              setStatus(msg.data.status);
              // Refresh full dashboard in background
              refreshDashboard();
            }
          } catch (e) {
            console.error('Failed to parse WebSocket message:', e);
          }
        };

        socket.onerror = () => {
          // Socket error
        };

        socket.onclose = () => {
          // Reconnect after 8s
          reconnectTimer = setTimeout(connectWebSocket, 8000);
        };
      } catch (err) {
        // Socket failed to initialize
      }
    };

    connectWebSocket();

    return () => {
      if (socket) socket.close();
      if (reconnectTimer) clearTimeout(reconnectTimer);
    };
  }, [refreshDashboard]);

  const simulateNewReading = (val?: number) => {
    const newVal = val !== undefined ? val : Math.round(120 + Math.random() * 20);
    setCurrentGlucose(newVal);
    if (newVal > 180) setStatus('high');
    else if (newVal < 70) setStatus('low');
    else setStatus('in_range');
  };

  return (
    <GlucoContext.Provider
      value={{
        currentGlucose,
        unit,
        trend,
        status,
        deviceConnected,
        unreadAlertCount,
        dashboardData,
        isLoading,
        setUnit,
        formatGlucose,
        formatUnitLabel,
        refreshDashboard,
        simulateNewReading,
      }}
    >
      {children}
    </GlucoContext.Provider>
  );
};

export const useGluco = () => {
  const context = useContext(GlucoContext);
  if (!context) {
    throw new Error('useGluco must be used within a GlucoProvider');
  }
  return context;
};
