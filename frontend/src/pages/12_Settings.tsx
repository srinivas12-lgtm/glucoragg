import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronRight, Smile, X, Edit3, Smartphone, Activity } from 'lucide-react';
import { BlueBlobCharacter } from '../components/Characters/BlueBlobCharacter';
import { useGluco } from '../store/GlucoContext';
import { useAuth } from '../store/AuthContext';
import { settingsApi, userApi } from '../api/services';
import { Profile, UserSettings } from '../types';
import { DiabetesTypeCode } from './DiabetesTypeSelection';

const DIABETES_LABELS: Record<string, string> = {
  type_1: 'Type 1',
  'Type 1': 'Type 1',
  type_2: 'Type 2',
  'Type 2': 'Type 2',
  other: 'Other',
  unknown: 'Not sure',
};

const normalizeTypeCode = (val?: string): DiabetesTypeCode => {
  const low = (val || '').trim().toLowerCase().replace(/\s+/g, '_');
  if (low === 'type_1' || low === 'type1') return 'type_1';
  if (low === 'type_2' || low === 'type2') return 'type_2';
  if (low === 'other') return 'other';
  return 'unknown';
};

export const SettingsPage: React.FC = () => {
  const navigate = useNavigate();
  const { unit, setUnit } = useGluco();
  const { logout } = useAuth();

  const [profile, setProfile] = useState<Profile>({
    id: 0,
    user_id: 0,
    name: '',
    age: 0,
    weight: 0,
    height: 0,
    diabetes_type: 'unknown',
    timezone: 'UTC',
    bio: '',
    avatar_type: 'blue_blob',
  });
  const [isEditingProfile, setIsEditingProfile] = useState(false);
  const [isEditingDiabetes, setIsEditingDiabetes] = useState(false);
  const [diabetesTypeInput, setDiabetesTypeInput] = useState<DiabetesTypeCode>('unknown');
  const [nameInput, setNameInput] = useState('');
  const [ageInput, setAgeInput] = useState('');
  const [weightInput, setWeightInput] = useState('');
  const [heightInput, setHeightInput] = useState('');

  const [settings, setSettings] = useState<UserSettings>({
    unit: 'mg/dL',
    forecast_horizon: 60,
    target_low: 70,
    target_high: 180,
    high_alert_threshold: 180,
    low_alert_threshold: 70,
    sound_and_haptics: true,
    theme: (localStorage.getItem('gluco_theme') as 'light' | 'dark' | 'colorful') || 'light',
    language: 'English',
  });

  const [isThresholdsOpen, setIsThresholdsOpen] = useState(false);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', settings.theme);
    localStorage.setItem('gluco_theme', settings.theme);
  }, [settings.theme]);

  useEffect(() => {
    userApi
      .getProfile()
      .then((p) => {
        setProfile(p);
        setNameInput(p.name);
        setAgeInput(p.age.toString());
        setWeightInput(p.weight.toString());
        setHeightInput(p.height.toString());
        setDiabetesTypeInput(normalizeTypeCode(p.diabetes_type));
      })
      .catch(() => {});

    settingsApi
      .getSettings()
      .then((s) => setSettings(s))
      .catch(() => {});
  }, []);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const updated = await userApi.updateProfile({
        name: nameInput,
        age: parseInt(ageInput) || 24,
        weight: parseFloat(weightInput) || 68,
        height: parseFloat(heightInput) || 170,
      });
      setProfile(updated);
    } catch {
      setProfile((prev) => ({
        ...prev,
        name: nameInput,
        age: parseInt(ageInput) || 24,
        weight: parseFloat(weightInput) || 68,
        height: parseFloat(heightInput) || 170,
      }));
    }
    setIsEditingProfile(false);
  };

  const handleSaveDiabetesType = async (newType: DiabetesTypeCode) => {
    setDiabetesTypeInput(newType);
    try {
      const res = await userApi.updateDiabetesType(newType);
      setProfile((prev) => ({ ...prev, diabetes_type: res.diabetes_type }));
      localStorage.setItem('gluco_diabetes_type', res.diabetes_type);
    } catch {
      setProfile((prev) => ({ ...prev, diabetes_type: newType }));
      localStorage.setItem('gluco_diabetes_type', newType);
    }
    setIsEditingDiabetes(false);
  };

  const toggleSound = async () => {
    const newVal = !settings.sound_and_haptics;
    setSettings((prev) => ({ ...prev, sound_and_haptics: newVal }));
    try {
      await settingsApi.updateSettings({ sound_and_haptics: newVal });
    } catch {}
  };

  const handleUnitCycle = () => {
    const nextUnit = unit === 'mg/dL' ? 'mmol/L' : 'mg/dL';
    setUnit(nextUnit);
    setSettings((prev) => ({ ...prev, unit: nextUnit }));
  };

  const handleHorizonCycle = async () => {
    const nextH = settings.forecast_horizon === 60 ? 30 : settings.forecast_horizon === 30 ? 90 : 60;
    setSettings((prev) => ({ ...prev, forecast_horizon: nextH }));
    try {
      await settingsApi.updateSettings({ forecast_horizon: nextH });
    } catch {}
  };

  const handleThemeSelect = async (t: 'light' | 'dark' | 'colorful') => {
    setSettings((prev) => ({ ...prev, theme: t }));
    try {
      await settingsApi.updateSettings({ theme: t });
    } catch {}
  };

  const handleLanguageCycle = async () => {
    const langs = ['English', 'Spanish', 'French'];
    const idx = langs.indexOf(settings.language);
    const nextLang = langs[(idx + 1) % langs.length];
    setSettings((prev) => ({ ...prev, language: nextLang }));
    try {
      await settingsApi.updateSettings({ language: nextLang });
    } catch {}
  };

  const handleSaveThresholds = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await settingsApi.updateSettings({
        target_low: settings.target_low,
        target_high: settings.target_high,
        low_alert_threshold: settings.low_alert_threshold,
        high_alert_threshold: settings.high_alert_threshold,
      });
    } catch {}
    setIsThresholdsOpen(false);
  };

  const handleLogout = async () => {
    await logout();
    navigate('/splash');
  };

  return (
    <div className="space-y-6 relative pb-8">
      {/* Header */}
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-4xl sm:text-5xl font-display tracking-tight text-gluco-black uppercase leading-none">
          PROFILE & SETTINGS
        </h1>
        <button
          onClick={() => setIsEditingProfile(true)}
          className="px-3.5 py-2 bg-gluco-lime rounded-xl border-2 border-gluco-black text-xs font-extrabold uppercase flex items-center gap-1.5 hover:bg-gluco-lime-light"
        >
          <Edit3 className="w-3.5 h-3.5" />
          <span>Edit Profile</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Profile Card + Stats + Quick Hardware/Diabetes Actions */}
        <div className="lg:col-span-5 space-y-4">
          <div className="bg-[#FAF8F2] rounded-3xl p-5 border-2 border-gluco-black space-y-4">
            <div className="flex items-center gap-4">
              <BlueBlobCharacter variant="avatar" className="shrink-0" />
              <div>
                <h2 className="text-2xl font-body font-extrabold text-gluco-black leading-tight">
                  {profile.name}
                </h2>
                <p className="text-xs font-medium text-gluco-black/65 mt-0.5">
                  {profile.bio}
                </p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 pt-2 border-t border-gluco-black/15">
              <div className="bg-white rounded-2xl p-3 border-2 border-gluco-black">
                <span className="text-[11px] font-semibold text-gluco-black/60 block">Age</span>
                <span className="text-xl font-body font-extrabold text-gluco-black">{profile.age}</span>
              </div>
              <button
                type="button"
                onClick={() => setIsEditingDiabetes(true)}
                className="bg-gluco-lime/60 hover:bg-gluco-lime rounded-2xl p-3 border-2 border-gluco-black text-left transition-colors"
              >
                <span className="text-[11px] font-semibold text-gluco-black/70 block">Diabetes Type</span>
                <span className="text-xl font-body font-extrabold text-gluco-black">
                  {DIABETES_LABELS[profile.diabetes_type] || profile.diabetes_type}
                </span>
              </button>
              <div className="bg-white rounded-2xl p-3 border-2 border-gluco-black">
                <span className="text-[11px] font-semibold text-gluco-black/60 block">Weight</span>
                <span className="text-xl font-body font-extrabold text-gluco-black">{profile.weight} kg</span>
              </div>
              <div className="bg-white rounded-2xl p-3 border-2 border-gluco-black">
                <span className="text-[11px] font-semibold text-gluco-black/60 block">Height</span>
                <span className="text-xl font-body font-extrabold text-gluco-black">{profile.height} cm</span>
              </div>
            </div>
          </div>

          <div className="bg-[#FAF8F2] rounded-3xl px-5 py-2 border-2 border-gluco-black divide-y divide-gluco-black/15">
            <button
              onClick={() => setIsEditingDiabetes(true)}
              className="w-full py-3.5 flex items-center justify-between text-left hover:opacity-80"
            >
              <div className="flex items-center gap-3">
                <Activity className="w-4 h-4 text-gluco-black" />
                <span className="font-body font-semibold text-sm text-gluco-black">
                  Diabetes Information
                </span>
              </div>
              <div className="flex items-center gap-1.5 text-xs font-bold text-gluco-black/65">
                <span>{DIABETES_LABELS[profile.diabetes_type] || profile.diabetes_type}</span>
                <ChevronRight className="w-4 h-4" />
              </div>
            </button>

            <button
              onClick={() => navigate('/devices')}
              className="w-full py-3.5 flex items-center justify-between text-left hover:opacity-80"
            >
              <div className="flex items-center gap-3">
                <Smartphone className="w-4 h-4 text-gluco-black" />
                <span className="font-body font-semibold text-sm text-gluco-black">
                  Connected Devices
                </span>
              </div>
              <ChevronRight className="w-4 h-4 text-gluco-black/65" />
            </button>
          </div>
        </div>

        {/* Right Column: Settings List + Sticker */}
        <div className="lg:col-span-7 space-y-5">
          <div className="bg-[#FAF8F2] rounded-3xl px-5 py-2 border-2 border-gluco-black divide-y divide-gluco-black/15">
            <button
              onClick={handleUnitCycle}
              className="w-full py-4 flex items-center justify-between text-left hover:opacity-80"
            >
              <span className="font-body font-semibold text-sm sm:text-base text-gluco-black">
                Units
              </span>
              <div className="flex items-center gap-1.5 text-xs sm:text-sm font-semibold text-gluco-black/65">
                <span>{unit}</span>
                <ChevronRight className="w-4 h-4" />
              </div>
            </button>

            <button
              onClick={handleHorizonCycle}
              className="w-full py-4 flex items-center justify-between text-left hover:opacity-80"
            >
              <span className="font-body font-semibold text-sm sm:text-base text-gluco-black">
                Forecast Horizon
              </span>
              <div className="flex items-center gap-1.5 text-xs sm:text-sm font-semibold text-gluco-black/65">
                <span>{settings.forecast_horizon} minutes</span>
                <ChevronRight className="w-4 h-4" />
              </div>
            </button>

            <button
              onClick={() => setIsThresholdsOpen(true)}
              className="w-full py-4 flex items-center justify-between text-left hover:opacity-80"
            >
              <span className="font-body font-semibold text-sm sm:text-base text-gluco-black">
                Alert Thresholds
              </span>
              <div className="flex items-center gap-1.5 text-xs sm:text-sm font-semibold text-gluco-black/65">
                <span>
                  {settings.low_alert_threshold}–{settings.high_alert_threshold}
                </span>
                <ChevronRight className="w-4 h-4 text-gluco-black/65" />
              </div>
            </button>

            <div className="py-4 flex items-center justify-between">
              <span className="font-body font-semibold text-sm sm:text-base text-gluco-black">
                Sound & Haptics
              </span>
              <button
                onClick={toggleSound}
                aria-label="Toggle Sound and Haptics"
                className={`w-12 h-7 rounded-full border-2 border-gluco-black transition-colors relative flex items-center p-0.5 ${
                  settings.sound_and_haptics ? 'bg-gluco-blue' : 'bg-zinc-300'
                }`}
              >
                <div
                  className={`w-5 h-5 rounded-full bg-white border border-gluco-black transition-transform ${
                    settings.sound_and_haptics ? 'translate-x-5' : 'translate-x-0'
                  }`}
                />
              </button>
            </div>

            <div className="py-4 space-y-2.5">
              <span className="font-body font-semibold text-sm sm:text-base text-gluco-black block">
                App Theme
              </span>
              <div className="grid grid-cols-3 bg-white p-1 rounded-2xl border-2 border-gluco-black max-w-sm">
                {(['light', 'dark', 'colorful'] as const).map((t) => (
                  <button
                    key={t}
                    onClick={() => handleThemeSelect(t)}
                    className={`py-1.5 text-xs font-bold rounded-xl transition-colors ${
                      settings.theme === t
                        ? 'bg-gluco-black text-white'
                        : 'text-gluco-black hover:bg-black/5'
                    }`}
                  >
                    {t.charAt(0).toUpperCase() + t.slice(1)}
                  </button>
                ))}
              </div>
            </div>

            <button
              onClick={handleLanguageCycle}
              className="w-full py-4 flex items-center justify-between text-left hover:opacity-80"
            >
              <span className="font-body font-semibold text-sm sm:text-base text-gluco-black">
                Language
              </span>
              <div className="flex items-center gap-1.5 text-xs sm:text-sm font-semibold text-gluco-black/65">
                <span>{settings.language}</span>
                <ChevronRight className="w-4 h-4" />
              </div>
            </button>

            <button
              onClick={handleLogout}
              className="w-full py-4 text-left font-body font-bold text-sm sm:text-base text-gluco-pink hover:opacity-80"
            >
              Log Out
            </button>
          </div>

          <div className="flex items-start justify-end pt-2 pr-2">
            <div className="relative inline-block">
              <div className="bg-gluco-lime text-gluco-black border-2 border-gluco-black px-4 py-2.5 -rotate-6 font-display text-sm sm:text-base uppercase leading-[1.05] tracking-wide select-none">
                GOOD<br />
                DATA<br />
                BRIGHTER<br />
                DAYS
              </div>
              <div className="absolute -top-3 -right-3 w-7 h-7 rounded-full bg-gluco-lime border-2 border-gluco-black flex items-center justify-center">
                <Smile className="w-4 h-4 text-gluco-black stroke-[2.2]" />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Edit Profile Modal */}
      {isEditingProfile && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
          <div className="bg-[#FAF8F2] w-full max-w-sm rounded-3xl border-2 border-gluco-black p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-gluco-black/15 pb-2">
              <h3 className="font-display text-2xl uppercase tracking-wide">Edit Profile</h3>
              <button
                onClick={() => setIsEditingProfile(false)}
                className="w-8 h-8 rounded-full bg-white border-2 border-gluco-black flex items-center justify-center hover:bg-zinc-100"
              >
                <X className="w-4 h-4 stroke-[2.8]" />
              </button>
            </div>

            <form onSubmit={handleSaveProfile} className="space-y-3">
              <div>
                <label className="text-xs font-extrabold uppercase tracking-wider block mb-1">Name</label>
                <input
                  type="text"
                  value={nameInput}
                  onChange={(e) => setNameInput(e.target.value)}
                  className="w-full p-2.5 bg-white rounded-xl border-2 border-gluco-black font-semibold text-sm"
                />
              </div>
              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="text-xs font-extrabold uppercase tracking-wider block mb-1">Age</label>
                  <input
                    type="number"
                    value={ageInput}
                    onChange={(e) => setAgeInput(e.target.value)}
                    className="w-full p-2 bg-white rounded-xl border-2 border-gluco-black font-semibold text-sm"
                  />
                </div>
                <div>
                  <label className="text-xs font-extrabold uppercase tracking-wider block mb-1">Weight</label>
                  <input
                    type="number"
                    value={weightInput}
                    onChange={(e) => setWeightInput(e.target.value)}
                    className="w-full p-2 bg-white rounded-xl border-2 border-gluco-black font-semibold text-sm"
                  />
                </div>
                <div>
                  <label className="text-xs font-extrabold uppercase tracking-wider block mb-1">Height</label>
                  <input
                    type="number"
                    value={heightInput}
                    onChange={(e) => setHeightInput(e.target.value)}
                    className="w-full p-2 bg-white rounded-xl border-2 border-gluco-black font-semibold text-sm"
                  />
                </div>
              </div>

              <button
                type="submit"
                className="w-full bg-gluco-black text-white py-3 rounded-2xl border-2 border-gluco-black font-display text-lg uppercase tracking-wider hover:bg-zinc-800 transition-colors mt-2"
              >
                Save Changes
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Diabetes Information Modal */}
      {isEditingDiabetes && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
          <div className="bg-[#FAF8F2] w-full max-w-sm rounded-3xl border-2 border-gluco-black p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-gluco-black/15 pb-2">
              <h3 className="font-display text-2xl uppercase tracking-wide">Diabetes Information</h3>
              <button
                onClick={() => setIsEditingDiabetes(false)}
                className="w-8 h-8 rounded-full bg-white border-2 border-gluco-black flex items-center justify-center hover:bg-zinc-100"
              >
                <X className="w-4 h-4 stroke-[2.8]" />
              </button>
            </div>

            <div className="space-y-2.5">
              {(
                [
                  { value: 'type_1', label: 'Type 1 Diabetes' },
                  { value: 'type_2', label: 'Type 2 Diabetes' },
                  { value: 'other', label: 'Other' },
                  { value: 'unknown', label: 'Not sure' },
                ] as const
              ).map((opt) => (
                <button
                  key={opt.value}
                  onClick={() => handleSaveDiabetesType(opt.value)}
                  className={`w-full px-4 py-3 rounded-2xl border-2 border-gluco-black text-left font-bold text-sm flex items-center justify-between transition-colors ${
                    diabetesTypeInput === opt.value
                      ? 'bg-gluco-lime text-gluco-black'
                      : 'bg-white hover:bg-zinc-50'
                  }`}
                >
                  <span>{opt.label}</span>
                  <span className="text-[10px] font-mono uppercase">{opt.value}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Alert Thresholds Modal */}
      {isThresholdsOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
          <div className="bg-[#FAF8F2] w-full max-w-sm rounded-3xl border-2 border-gluco-black p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-gluco-black/15 pb-2">
              <h3 className="font-display text-2xl uppercase tracking-wide text-gluco-black">
                Alert Thresholds
              </h3>
              <button
                onClick={() => setIsThresholdsOpen(false)}
                className="w-8 h-8 rounded-full bg-white border-2 border-gluco-black flex items-center justify-center hover:bg-zinc-100"
              >
                <X className="w-4 h-4 stroke-[2.8]" />
              </button>
            </div>

            <form onSubmit={handleSaveThresholds} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-extrabold uppercase tracking-wider block mb-1">
                    Low Alert (mg/dL)
                  </label>
                  <input
                    type="number"
                    value={settings.low_alert_threshold}
                    onChange={(e) =>
                      setSettings((prev) => ({ ...prev, low_alert_threshold: Number(e.target.value) || 70 }))
                    }
                    className="w-full p-2.5 bg-white rounded-xl border-2 border-gluco-black font-semibold text-sm"
                  />
                </div>
                <div>
                  <label className="text-xs font-extrabold uppercase tracking-wider block mb-1">
                    High Alert (mg/dL)
                  </label>
                  <input
                    type="number"
                    value={settings.high_alert_threshold}
                    onChange={(e) =>
                      setSettings((prev) => ({ ...prev, high_alert_threshold: Number(e.target.value) || 180 }))
                    }
                    className="w-full p-2.5 bg-white rounded-xl border-2 border-gluco-black font-semibold text-sm"
                  />
                </div>
              </div>

              <button
                type="submit"
                className="w-full bg-gluco-black text-white py-3 rounded-2xl border-2 border-gluco-black font-display text-lg uppercase tracking-wider hover:bg-zinc-800 transition-colors"
              >
                Save Thresholds
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
