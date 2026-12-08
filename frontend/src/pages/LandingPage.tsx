import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight, ShieldCheck, Activity, BellRing, Sparkles,
  HeartPulse, Clock, CheckCircle2, ChevronDown, ChevronUp,
  Cpu, Database, FlaskConical, Users, Stethoscope, Utensils
} from 'lucide-react';
import {
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, ReferenceLine
} from 'recharts';

export const LandingPage: React.FC = () => {
  const navigate = useNavigate();

  // Interactive Patient Simulator state (plain-English controls)
  const [currentVal, setCurrentVal] = useState<number>(126);
  const [mealCarbs, setMealCarbs] = useState<number>(40);
  const [activity, setActivity] = useState<'rest' | 'walk' | 'workout'>('walk');
  const [showTechDetails, setShowTechDetails] = useState<boolean>(false);

  const computeProjection = () => {
    const carbLift = (mealCarbs / 50) * 38;
    const actDrop = activity === 'walk' ? -18 : activity === 'workout' ? -34 : 0;
    const netPerMin = (carbLift + actDrop) / 60;

    return [
      { time: 'Now', value: currentVal, band: [currentVal, currentVal] },
      { time: '+15m', value: Math.round(currentVal + netPerMin * 15 + 4), low: Math.round(currentVal + netPerMin * 15 - 4), high: Math.round(currentVal + netPerMin * 15 + 12) },
      { time: '+30m', value: Math.round(currentVal + netPerMin * 30 + 8), low: Math.round(currentVal + netPerMin * 30 - 5), high: Math.round(currentVal + netPerMin * 30 + 20) },
      { time: '+45m', value: Math.round(currentVal + netPerMin * 45 + 10), low: Math.round(currentVal + netPerMin * 45 - 6), high: Math.round(currentVal + netPerMin * 45 + 25) },
      { time: '+60m', value: Math.round(currentVal + netPerMin * 60 + 11), low: Math.round(currentVal + netPerMin * 60 - 7), high: Math.round(currentVal + netPerMin * 60 + 28) },
    ];
  };

  const chartData = computeProjection();
  const peakVal = Math.max(...chartData.map((d) => d.value));
  const endVal = chartData[chartData.length - 1].value;
  const isHighRisk = peakVal > 180;
  const isLowRisk = endVal < 70;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 font-body antialiased">
      {/* Top Navigation */}
      <header className="sticky top-0 z-40 bg-white/90 backdrop-blur-md border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-6 lg:px-10 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-teal-700 text-white flex items-center justify-center shadow-sm">
              <HeartPulse className="w-5 h-5" />
            </div>
            <span className="text-xl font-display font-extrabold tracking-tight text-slate-900">
              GLUCO
            </span>
            <span className="hidden sm:inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-teal-50 text-teal-700 border border-teal-200">
              Proactive Diabetes Care
            </span>
          </div>

          <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-slate-600">
            <a href="#how-it-works" className="hover:text-teal-700 transition-colors">How It Works</a>
            <a href="#simulator" className="hover:text-teal-700 transition-colors">Live Preview</a>
            <a href="#who-its-for" className="hover:text-teal-700 transition-colors">Who It’s For</a>
            <a href="#research" className="hover:text-teal-700 transition-colors">Clinical Science</a>
          </nav>

          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate('/auth')}
              className="hidden sm:inline-flex px-4 py-2 text-sm font-semibold text-slate-700 hover:text-slate-900 transition-colors"
            >
              Sign In
            </button>
            <button
              onClick={() => navigate('/dashboard')}
              className="px-4 py-2.5 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-sm font-semibold shadow-sm transition-all flex items-center gap-2"
            >
              <span>Open Dashboard</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section — Pure Business & Patient Clarity */}
      <section className="relative overflow-hidden bg-gradient-to-b from-white via-slate-50 to-slate-50 pt-14 pb-20 lg:pt-20 lg:pb-28 border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-6 lg:px-10 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            className="lg:col-span-6 space-y-6"
          >
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
              <span>Continuous Glucose Forecasting for Type 1 &amp; Type 2</span>
            </div>

            <h1 className="text-4xl sm:text-5xl lg:text-[3.4rem] font-display font-extrabold text-slate-900 leading-[1.1] tracking-tight">
              Know where your glucose is heading—<span className="text-teal-700">60 minutes ahead.</span>
            </h1>

            <p className="text-lg text-slate-600 leading-relaxed max-w-xl">
              GLUCO connects with your continuous glucose monitor to warn you before a high spike or dangerous low happens, paired with simple, personalized meal and activity guidance.
            </p>

            <div className="flex flex-wrap items-center gap-4 pt-2">
              <button
                onClick={() => navigate('/dashboard')}
                className="px-6 py-3.5 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-base font-semibold shadow-md transition-all flex items-center gap-2"
              >
                <span>Try Live Demo Dashboard</span>
                <ArrowRight className="w-4 h-4" />
              </button>
              <a
                href="#simulator"
                className="px-6 py-3.5 bg-white hover:bg-slate-100 text-slate-800 border border-slate-300 rounded-xl text-base font-semibold transition-all"
              >
                See How Meals Affect Glucose
              </a>
            </div>

            <div className="grid grid-cols-3 gap-4 pt-6 border-t border-slate-200 max-w-lg">
              <div>
                <p className="text-2xl font-display font-bold text-slate-900">60 min</p>
                <p className="text-xs text-slate-500">Early warning window</p>
              </div>
              <div>
                <p className="text-2xl font-display font-bold text-slate-900">24 / 7</p>
                <p className="text-xs text-slate-500">Real-time sensor sync</p>
              </div>
              <div>
                <p className="text-2xl font-display font-bold text-slate-900">T1D &amp; T2D</p>
                <p className="text-xs text-slate-500">Personalized to you</p>
              </div>
            </div>
          </motion.div>

          {/* Hero Visual: Clean Product Preview Card */}
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
            className="lg:col-span-6"
          >
            <div className="bg-white rounded-3xl border border-slate-200 shadow-xl p-6 sm:p-8 space-y-6">
              <div className="flex items-start justify-between">
                <div>
                  <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Current Reading
                  </span>
                  <div className="flex items-baseline gap-2 mt-1">
                    <span className="text-5xl font-display font-extrabold text-slate-900 font-mono">
                      128
                    </span>
                    <span className="text-sm font-semibold text-slate-500">mg/dL</span>
                  </div>
                </div>
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  In Target Range
                </span>
              </div>

              <div className="h-52 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                    <defs>
                      <linearGradient id="heroTeal" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#0F766E" stopOpacity={0.2} />
                        <stop offset="95%" stopColor="#0F766E" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <XAxis dataKey="time" tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                    <YAxis domain={[60, 220]} tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                    <Tooltip />
                    <ReferenceLine y={180} stroke="#F59E0B" strokeDasharray="4 4" />
                    <ReferenceLine y={70} stroke="#EF4444" strokeDasharray="4 4" />
                    <Area
                      type="monotone"
                      dataKey="value"
                      stroke="#0F766E"
                      strokeWidth={3}
                      fill="url(#heroTeal)"
                      name="Projected Glucose"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>

              <div className="flex items-center justify-between p-4 rounded-2xl bg-slate-50 border border-slate-200">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-teal-100 text-teal-700 flex items-center justify-center">
                    <BellRing className="w-5 h-5" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-slate-900">No urgent spikes expected</p>
                    <p className="text-xs text-slate-500">Projected to stay within 70–180 mg/dL over the next hour.</p>
                  </div>
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* How It Works — Plain Language */}
      <section id="how-it-works" className="py-20 max-w-7xl mx-auto px-6 lg:px-10">
        <div className="text-center max-w-2xl mx-auto mb-14 space-y-3">
          <span className="text-xs font-bold uppercase tracking-widest text-teal-700">How It Works</span>
          <h2 className="text-3xl sm:text-4xl font-display font-extrabold text-slate-900">
            Simple daily protection, powered by your sensor
          </h2>
          <p className="text-slate-600">
            No complicated setup. GLUCO turns your continuous sensor stream into clear, timely guidance.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[
            {
              icon: Activity,
              step: '01',
              title: 'Connect Your CGM Sensor',
              desc: 'Sync readings seamlessly from Dexcom, FreeStyle Libre, or compatible Bluetooth sensors in seconds.',
            },
            {
              icon: Clock,
              step: '02',
              title: 'See 60 Minutes Ahead',
              desc: 'Know whether your glucose is heading toward a spike or a low—with plenty of time to act.',
            },
            {
              icon: Sparkles,
              step: '03',
              title: 'Get Tailored Care Tips',
              desc: 'Receive practical suggestions on meal portions, timing a short walk, and staying in your target zone.',
            },
          ].map((item) => (
            <div
              key={item.step}
              className="bg-white rounded-2xl border border-slate-200 p-7 shadow-sm hover:shadow-md transition-shadow space-y-4"
            >
              <div className="flex items-center justify-between">
                <div className="w-11 h-11 rounded-xl bg-teal-50 text-teal-700 flex items-center justify-center border border-teal-100">
                  <item.icon className="w-5 h-5" />
                </div>
                <span className="text-xs font-mono font-bold text-slate-400">STEP {item.step}</span>
              </div>
              <h3 className="text-xl font-display font-bold text-slate-900">{item.title}</h3>
              <p className="text-sm text-slate-600 leading-relaxed">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Interactive Meal & Activity Preview */}
      <section id="simulator" className="py-20 bg-white border-y border-slate-200">
        <div className="max-w-7xl mx-auto px-6 lg:px-10 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-5 space-y-6">
            <span className="text-xs font-bold uppercase tracking-widest text-teal-700">Interactive Preview</span>
            <h2 className="text-3xl font-display font-extrabold text-slate-900">
              See how everyday choices shape your next hour
            </h2>
            <p className="text-sm text-slate-600 leading-relaxed">
              Adjust your starting glucose, meal carbs, and movement to preview how GLUCO communicates upcoming changes in plain language.
            </p>

            <div className="space-y-5 bg-slate-50 p-6 rounded-2xl border border-slate-200">
              <div>
                <div className="flex justify-between text-sm font-semibold mb-2">
                  <span className="text-slate-700">Starting Glucose</span>
                  <span className="font-mono text-teal-700">{currentVal} mg/dL</span>
                </div>
                <input
                  type="range"
                  min={75}
                  max={200}
                  value={currentVal}
                  onChange={(e) => setCurrentVal(Number(e.target.value))}
                  className="w-full accent-teal-700"
                />
              </div>

              <div>
                <div className="flex justify-between text-sm font-semibold mb-2">
                  <span className="text-slate-700 flex items-center gap-1.5">
                    <Utensils className="w-4 h-4 text-slate-400" /> Meal Carbohydrates
                  </span>
                  <span className="font-mono text-teal-700">{mealCarbs} g</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={90}
                  step={5}
                  value={mealCarbs}
                  onChange={(e) => setMealCarbs(Number(e.target.value))}
                  className="w-full accent-teal-700"
                />
              </div>

              <div>
                <span className="block text-sm font-semibold text-slate-700 mb-2">Activity After Eating</span>
                <div className="grid grid-cols-3 gap-2">
                  {[
                    { id: 'rest', label: 'Resting' },
                    { id: 'walk', label: '15m Walk' },
                    { id: 'workout', label: 'Workout' },
                  ].map((opt) => (
                    <button
                      key={opt.id}
                      onClick={() => setActivity(opt.id as 'rest' | 'walk' | 'workout')}
                      className={`py-2 px-3 rounded-xl text-xs font-semibold border transition-all ${
                        activity === opt.id
                          ? 'bg-teal-700 text-white border-teal-700 shadow-sm'
                          : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-100'
                      }`}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <div className="lg:col-span-7 bg-slate-50 rounded-3xl border border-slate-200 p-6 sm:p-8 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-lg font-display font-bold text-slate-900">60-Minute Outlook</h3>
                <p className="text-xs text-slate-500">Shaded range shows expected upper &amp; lower bounds</p>
              </div>
              <span className={`px-3 py-1 rounded-full text-xs font-semibold border ${
                isLowRisk
                  ? 'bg-rose-50 text-rose-700 border-rose-200'
                  : isHighRisk
                  ? 'bg-amber-50 text-amber-700 border-amber-200'
                  : 'bg-emerald-50 text-emerald-700 border-emerald-200'
              }`}>
                {isLowRisk
                  ? `Low Risk: ~${endVal} mg/dL`
                  : isHighRisk
                  ? `May Peak at ~${peakVal} mg/dL`
                  : `Expected ~${endVal} mg/dL (In Range)`}
              </span>
            </div>

            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <XAxis dataKey="time" tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                  <YAxis domain={[50, 260]} tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                  <Tooltip />
                  <ReferenceLine y={180} stroke="#F59E0B" strokeDasharray="4 4" label={{ value: 'High (180)', position: 'insideTopRight', fill: '#D97706', fontSize: 11 }} />
                  <ReferenceLine y={70} stroke="#EF4444" strokeDasharray="4 4" label={{ value: 'Low (70)', position: 'insideBottomRight', fill: '#DC2626', fontSize: 11 }} />
                  <Area type="monotone" dataKey="high" stroke="none" fill="#CCFBF1" fillOpacity={0.7} name="Upper Bound" />
                  <Area type="monotone" dataKey="value" stroke="#0F766E" strokeWidth={3} fill="none" name="Projected Glucose" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </section>

      {/* Who It's For — Clear Business Value */}
      <section id="who-its-for" className="py-20 max-w-7xl mx-auto px-6 lg:px-10">
        <div className="text-center max-w-2xl mx-auto mb-14 space-y-3">
          <span className="text-xs font-bold uppercase tracking-widest text-teal-700">Built For Real Life</span>
          <h2 className="text-3xl sm:text-4xl font-display font-extrabold text-slate-900">
            Designed for patients, families, and care teams
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[
            {
              icon: Users,
              title: 'People with T1D & T2D',
              desc: 'Stay ahead of post-meal spikes and overnight lows with calm, actionable alerts instead of constant fingersticks.',
            },
            {
              icon: ShieldCheck,
              title: 'Caregivers & Families',
              desc: 'Peace of mind knowing early warnings trigger well before glucose crosses unsafe thresholds.',
            },
            {
              icon: Stethoscope,
              title: 'Clinics & Care Teams',
              desc: 'Clear 24-hour trends, meal correlations, and structured logs ready for faster clinical consultations.',
            },
          ].map((card) => (
            <div key={card.title} className="bg-white rounded-2xl border border-slate-200 p-7 shadow-sm space-y-3">
              <div className="w-11 h-11 rounded-xl bg-slate-100 text-teal-700 flex items-center justify-center">
                <card.icon className="w-5 h-5" />
              </div>
              <h3 className="text-lg font-display font-bold text-slate-900">{card.title}</h3>
              <p className="text-sm text-slate-600 leading-relaxed">{card.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Separate Technical & Research Section (Collapsed/Secondary so clients aren't overwhelmed) */}
      <section id="research" className="py-16 bg-slate-900 text-slate-100">
        <div className="max-w-5xl mx-auto px-6 lg:px-10">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-1">
              <span className="text-xs font-bold uppercase tracking-widest text-teal-400">
                For Researchers &amp; Engineers
              </span>
              <h2 className="text-2xl font-display font-bold text-white">
                Peer-Reviewed Science Behind GLUCO
              </h2>
              <p className="text-sm text-slate-400">
                Based on IEEE TBCAS (2024): Population-Specific Glucose Prediction with Transformer-Based Deep Learning on the Edge.
              </p>
            </div>

            <button
              onClick={() => setShowTechDetails(!showTechDetails)}
              className="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-sm font-semibold text-white flex items-center gap-2 self-start sm:self-center transition-colors"
            >
              <span>{showTechDetails ? 'Hide Technical Specs' : 'View Technical Architecture'}</span>
              {showTechDetails ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </button>
          </div>

          {showTechDetails && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-5 mt-8 pt-8 border-t border-slate-800">
              <div className="bg-slate-800/60 rounded-2xl p-5 border border-slate-700 space-y-2">
                <div className="flex items-center gap-2 text-teal-400 font-semibold text-sm">
                  <FlaskConical className="w-4 h-4" />
                  <span>EPS-TFT Architecture</span>
                </div>
                <p className="text-xs text-slate-300 leading-relaxed">
                  Uses Gated Residual Networks (GRN), Variable Selection Networks (VSN), LSTM Encoder-Decoder, Multi-Head Self-Attention, and 7-quantile Pinball Loss over a 120-min lookback window.
                </p>
              </div>

              <div className="bg-slate-800/60 rounded-2xl p-5 border border-slate-700 space-y-2">
                <div className="flex items-center gap-2 text-teal-400 font-semibold text-sm">
                  <Database className="w-4 h-4" />
                  <span>Clinical Validation</span>
                </div>
                <p className="text-xs text-slate-300 leading-relaxed">
                  Evaluated on 124 participants across OhioT1DM (T1D) and ShanghaiDM (T1D &amp; T2D) using RMSE, MAE, MAPE, Clarke Error Grid, and glucose-specific RMSE (gRMSE).
                </p>
              </div>

              <div className="bg-slate-800/60 rounded-2xl p-5 border border-slate-700 space-y-2">
                <div className="flex items-center gap-2 text-teal-400 font-semibold text-sm">
                  <Cpu className="w-4 h-4" />
                  <span>Edge &amp; Safety Ready</span>
                </div>
                <p className="text-xs text-slate-300 leading-relaxed">
                  Compact footprint (282.4 KB Flash, 14.7 KB RAM on Nordic nRF52832 BLE SoC) with causal linear extrapolation and missing-CGM safety alerts.
                </p>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-slate-950 text-slate-400 py-8 px-6 lg:px-10 text-xs">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4">
          <span className="font-semibold text-slate-200">GLUCO — Proactive Glucose Monitoring &amp; Care</span>
          <span>For educational and decision-support demonstration only. Not a substitute for medical advice.</span>
        </div>
      </footer>
    </div>
  );
};
