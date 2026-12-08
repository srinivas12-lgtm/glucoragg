import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { AuthProvider, useAuth } from './store/AuthContext';
import { GlucoProvider } from './store/GlucoContext';
import { WebLayout } from './components/WebLayout';
import { MobileFrame } from './components/MobileFrame';

import { LandingPage } from './pages/LandingPage';
import { DashboardPage } from './pages/04_Dashboard';
import { ForecastPage } from './pages/05_Forecast';
import { InsightsPage } from './pages/06_Insights';
import { AlertsPage } from './pages/07_Alerts';
import { LogPage } from './pages/08_Log';
import { SettingsPage } from './pages/12_Settings';
import { ConnectDevicePage } from './pages/03_ConnectDevice';
import { GlucoseMonitorPage } from './pages/GlucoseMonitor';
import { LoginPage } from './pages/LoginPage';
import { SignupPage } from './pages/SignupPage';
import { SplashPage } from './pages/01_Splash';
import { OnboardingPage } from './pages/02_Onboarding';
import { DiabetesTypeSelection } from './pages/DiabetesTypeSelection';

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="min-h-screen w-full bg-[#F5F2E8] flex items-center justify-center text-gluco-black font-display text-2xl uppercase">
        Checking session...
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <Router>
      <AuthProvider>
        <GlucoProvider>
          <Routes>
            {/* Public Entry & Auth Routes */}
            <Route path="/" element={<SplashPage />} />
            <Route path="/splash" element={<SplashPage />} />
            <Route path="/onboarding" element={<OnboardingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/auth" element={<LoginPage />} />
            <Route path="/signup" element={<SignupPage />} />
            <Route path="/register" element={<SignupPage />} />
            <Route path="/landing" element={<LandingPage />} />

            {/* Protected Onboarding / Setup Steps */}
            <Route
              path="/diabetes-type"
              element={
                <ProtectedRoute>
                  <DiabetesTypeSelection />
                </ProtectedRoute>
              }
            />
            <Route
              path="/connect-cgm"
              element={
                <ProtectedRoute>
                  <ConnectDevicePage />
                </ProtectedRoute>
              }
            />

            {/* Protected Core App Screens */}
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <WebLayout><DashboardPage /></WebLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/monitor"
              element={
                <ProtectedRoute>
                  <WebLayout><GlucoseMonitorPage /></WebLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/forecast"
              element={
                <ProtectedRoute>
                  <WebLayout><ForecastPage /></WebLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/insights"
              element={
                <ProtectedRoute>
                  <WebLayout><InsightsPage /></WebLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/alerts"
              element={
                <ProtectedRoute>
                  <WebLayout><AlertsPage /></WebLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/log"
              element={
                <ProtectedRoute>
                  <WebLayout><LogPage /></WebLayout>
                </ProtectedRoute>
              }
            />
            <Route path="/profile" element={<Navigate to="/settings" replace />} />
            <Route
              path="/settings"
              element={
                <ProtectedRoute>
                  <WebLayout><SettingsPage /></WebLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/devices"
              element={
                <ProtectedRoute>
                  <WebLayout><ConnectDevicePage /></WebLayout>
                </ProtectedRoute>
              }
            />

            <Route
              path="/mobile"
              element={
                <ProtectedRoute>
                  <MobileFrame><DashboardPage /></MobileFrame>
                </ProtectedRoute>
              }
            />

            {/* Fallback */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </GlucoProvider>
      </AuthProvider>
    </Router>
  );
};

export default App;
