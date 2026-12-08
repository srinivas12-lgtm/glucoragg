import React, { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { ArrowRight, Lock, Mail } from 'lucide-react';
import { useAuth } from '../store/AuthContext';
import { useGluco } from '../store/GlucoContext';
import { BlueBlobCharacter } from '../components/Characters/BlueBlobCharacter';

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { login, isLoading } = useAuth();
  const { refreshDashboard } = useGluco();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);

  const fromPath = (location.state as any)?.from || '/dashboard';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await login(email.trim(), password);
      await refreshDashboard();
      navigate(fromPath, { replace: true });
    } catch (err: any) {
      setError(err?.message || 'Incorrect email or password.');
    }
  };

  return (
    <div className="min-h-screen w-full bg-[#F5F2E8] text-gluco-black flex items-center justify-center px-4 py-8">
      <div className="w-full max-w-md bg-[#FAF8F2] rounded-3xl border-2 border-gluco-black p-6 sm:p-8 space-y-6">
        <div className="flex items-center justify-between">
          <Link to="/" className="text-3xl font-display tracking-tight text-gluco-black uppercase">
            GLUCO
          </Link>
          <Link
            to="/signup"
            className="text-xs font-extrabold uppercase tracking-wider text-gluco-blue hover:underline"
          >
            Create Account
          </Link>
        </div>

        <div className="text-center space-y-2">
          <div className="flex justify-center">
            <BlueBlobCharacter variant="avatar" />
          </div>
          <h1 className="text-3xl sm:text-4xl font-display tracking-tight text-gluco-black uppercase leading-none">
            SIGN IN TO GLUCO
          </h1>
          <p className="text-xs sm:text-sm font-medium text-gluco-black/70">
            Access your personal glucose readings, forecasts, and alerts.
          </p>
        </div>

        {error && (
          <div className="p-3 bg-gluco-pink-light border-2 border-gluco-black rounded-2xl text-xs font-bold text-gluco-black">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-extrabold uppercase tracking-wider mb-1">Email</label>
            <div className="relative flex items-center">
              <Mail className="absolute left-3.5 w-4 h-4 text-gluco-black/50" />
              <input
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full pl-10 pr-3 py-2.5 bg-white rounded-xl border-2 border-gluco-black font-semibold text-sm focus:outline-none focus:ring-2 focus:ring-gluco-blue"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-extrabold uppercase tracking-wider mb-1">Password</label>
            <div className="relative flex items-center">
              <Lock className="absolute left-3.5 w-4 h-4 text-gluco-black/50" />
              <input
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full pl-10 pr-3 py-2.5 bg-white rounded-xl border-2 border-gluco-black font-semibold text-sm focus:outline-none focus:ring-2 focus:ring-gluco-blue"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={isLoading}
            className="w-full bg-gluco-black text-white py-3.5 rounded-2xl border-2 border-gluco-black font-display text-lg uppercase tracking-wider hover:bg-zinc-800 transition-colors flex items-center justify-center gap-2 disabled:opacity-50"
          >
            <span>{isLoading ? 'Signing In...' : 'Sign In'}</span>
            <ArrowRight className="w-5 h-5 stroke-[2.5]" />
          </button>
        </form>

        <div className="text-center text-xs font-medium text-gluco-black/70 pt-2 border-t border-gluco-black/15">
          New to GLUCO?{' '}
          <Link to="/signup" className="font-extrabold text-gluco-blue hover:underline">
            Sign up here
          </Link>
        </div>
      </div>
    </div>
  );
};
