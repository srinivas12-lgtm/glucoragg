import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, Check, Lock, Mail, User } from 'lucide-react';
import { useAuth } from '../store/AuthContext';
import { useGluco } from '../store/GlucoContext';
import { BlueBlobCharacter } from '../components/Characters/BlueBlobCharacter';

export const SignupPage: React.FC = () => {
  const navigate = useNavigate();
  const { register, isLoading } = useAuth();
  const { refreshDashboard } = useGluco();

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [diabetesType, setDiabetesType] = useState<'type_1' | 'type_2' | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!diabetesType) {
      setError('Please select your diabetes type (Type 1 or Type 2).');
      return;
    }
    if (password.length < 6) {
      setError('Password must be at least 6 characters.');
      return;
    }

    try {
      await register(email.trim(), password, name.trim(), diabetesType);
      await refreshDashboard();
      navigate('/dashboard', { replace: true });
    } catch (err: any) {
      setError(err?.message || 'Registration failed. Please check your details.');
    }
  };

  return (
    <div className="min-h-screen w-full bg-[#F5F2E8] text-gluco-black flex items-center justify-center px-4 py-8">
      <div className="w-full max-w-lg bg-[#FAF8F2] rounded-3xl border-2 border-gluco-black p-6 sm:p-8 space-y-5">
        <div className="flex items-center justify-between">
          <Link to="/" className="text-3xl font-display tracking-tight text-gluco-black uppercase">
            GLUCO
          </Link>
          <Link
            to="/login"
            className="text-xs font-extrabold uppercase tracking-wider text-gluco-blue hover:underline"
          >
            Already have an account?
          </Link>
        </div>

        <div className="text-center space-y-2">
          <div className="flex justify-center">
            <BlueBlobCharacter variant="avatar" />
          </div>
          <h1 className="text-3xl sm:text-4xl font-display tracking-tight text-gluco-black uppercase leading-none">
            CREATE YOUR ACCOUNT
          </h1>
          <p className="text-xs sm:text-sm font-medium text-gluco-black/70">
            Set up your private glucose monitoring & forecasting profile.
          </p>
        </div>

        {error && (
          <div className="p-3 bg-gluco-pink-light border-2 border-gluco-black rounded-2xl text-xs font-bold text-gluco-black">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-extrabold uppercase tracking-wider mb-1">Full Name</label>
            <div className="relative flex items-center">
              <User className="absolute left-3.5 w-4 h-4 text-gluco-black/50" />
              <input
                type="text"
                required
                autoComplete="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Alex"
                className="w-full pl-10 pr-3 py-2.5 bg-white rounded-xl border-2 border-gluco-black font-semibold text-sm focus:outline-none focus:ring-2 focus:ring-gluco-blue"
              />
            </div>
          </div>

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
                minLength={6}
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Minimum 6 characters"
                className="w-full pl-10 pr-3 py-2.5 bg-white rounded-xl border-2 border-gluco-black font-semibold text-sm focus:outline-none focus:ring-2 focus:ring-gluco-blue"
              />
            </div>
          </div>

          <div className="space-y-2">
            <label className="block text-xs font-extrabold uppercase tracking-wider">
              Diabetes Type
            </label>
            <div className="grid grid-cols-2 gap-3">
              {(
                [
                  { value: 'type_1', label: 'Type 1 Diabetes', desc: 'Insulin-dependent CGM' },
                  { value: 'type_2', label: 'Type 2 Diabetes', desc: 'Metabolic management' },
                ] as const
              ).map((opt) => {
                const selected = diabetesType === opt.value;
                return (
                  <button
                    key={opt.value}
                    type="button"
                    onClick={() => setDiabetesType(opt.value)}
                    aria-pressed={selected}
                    className={`p-3 rounded-2xl border-2 border-gluco-black text-left transition-colors flex items-start justify-between gap-2 ${
                      selected ? 'bg-gluco-lime' : 'bg-white hover:bg-zinc-50'
                    }`}
                  >
                    <div>
                      <div className="font-display text-lg uppercase text-gluco-black leading-tight">
                        {opt.label}
                      </div>
                      <div className="text-[11px] font-medium text-gluco-black/70">{opt.desc}</div>
                    </div>
                    <div
                      className={`w-5 h-5 rounded-full border-2 border-gluco-black flex items-center justify-center shrink-0 mt-0.5 ${
                        selected ? 'bg-gluco-black text-white' : 'bg-white'
                      }`}
                    >
                      {selected && <Check className="w-3 h-3 stroke-[3]" />}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          <button
            type="submit"
            disabled={isLoading}
            className="w-full bg-gluco-black text-white py-3.5 rounded-2xl border-2 border-gluco-black font-display text-lg uppercase tracking-wider hover:bg-zinc-800 transition-colors flex items-center justify-center gap-2 disabled:opacity-50"
          >
            <span>{isLoading ? 'Creating Account...' : 'Sign Up'}</span>
            <ArrowRight className="w-5 h-5 stroke-[2.5]" />
          </button>
        </form>

        <div className="text-center text-xs font-medium text-gluco-black/70 pt-2 border-t border-gluco-black/15">
          Already registered?{' '}
          <Link to="/login" className="font-extrabold text-gluco-blue hover:underline">
            Sign in instead
          </Link>
        </div>
      </div>
    </div>
  );
};
