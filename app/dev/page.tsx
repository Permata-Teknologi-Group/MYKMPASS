'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuthStore } from '@/store/auth';
import api from '@/lib/axios';

// ─────────────────────────────────────────
// Types
// ─────────────────────────────────────────

interface SystemInfo {
  python_version: string; django_version: string; platform: string;
  database: string; total_users: number; total_active_tokens: number;
  installed_packages: { name: string; version: string }[];
}

interface TokenInfo {
  token_preview: string; user_id: string; username: string;
  email: string; is_developer: boolean;
}

interface UserAdmin {
  id: string; username: string; email: string; phone_number: string | null;
  profile_picture: string; is_developer: boolean; is_staff: boolean;
  is_superuser: boolean; is_active: boolean; created_at: string; last_login: string | null;
}

interface ApiLog {
  id: number; method: string; path: string; status_code: number;
  duration_ms: number; user_id: string | null; ip_address: string; created_at: string;
}

interface LogStats {
  total_requests: number; total_errors: number; error_rate: number;
  avg_duration_ms: number; by_method: Record<string, number>;
  by_status: Record<string, number>;
  slowest_endpoints: { method: string; path: string; duration_ms: number; status_code: number }[];
}

interface DbHealth {
  status: string; vendor: string;
  tables: Record<string, { size: string; row_count: number }>;
}

// ─────────────────────────────────────────
// Main
// ─────────────────────────────────────────

interface DevDashboardPageProps {
  isDark?: boolean;
}

export default function DevDashboardPage({ isDark = false }: DevDashboardPageProps) {
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const clearAuth = useAuthStore((s) => s.clearAuth);

  const [feedback, setFeedback] = useState('');
  const [feedbackType, setFeedbackType] = useState<'ok' | 'err'>('ok');

  const [systemInfo, setSystemInfo] = useState<SystemInfo | null>(null);
  const [tokens, setTokens] = useState<TokenInfo[]>([]);
  const [pkgSearch, setPkgSearch] = useState('');

  // ── Guard ──
  useEffect(() => {
    if (user && !user.is_developer) router.replace('/unauthorized');
  }, [user]);

  // ── Feedback ──
  const showFeedback = (msg: string, type: 'ok' | 'err' = 'ok') => {
    setFeedback(msg); setFeedbackType(type);
    setTimeout(() => setFeedback(''), 5000);
  };

  // ── Fetch helpers ──
  const fetchSystem = async () => {
    try { const r = await api.get('/dev/system'); setSystemInfo(r.data); }
    catch { showFeedback('Gagal memuat system info.', 'err'); }
  };

  const fetchTokens = async () => {
    try { const r = await api.get('/dev/tokens'); setTokens(r.data); }
    catch { showFeedback('Gagal memuat tokens.', 'err'); }
  };

  useEffect(() => {
    fetchSystem();
    fetchTokens();
  }, []);

  // ── Actions ──
  const revokeUserTokens = async (userId: string) => {
    try {
      const r = await api.delete(`/dev/tokens/${userId}`);
      showFeedback(r.data);
      fetchTokens();
    } catch { showFeedback('Gagal revoke token.', 'err'); }
  };

  const revokeAllTokens = async () => {
    if (!confirm('Revoke semua token kecuali milik kamu?')) return;
    try { const r = await api.delete('/dev/tokens'); showFeedback(r.data); fetchTokens(); }
    catch { showFeedback('Gagal.', 'err'); }
  };

  const logout = () => {
    clearAuth();
    document.cookie = 'token=;path=/;max-age=0';
    document.cookie = 'user=;path=/;max-age=0';
    window.location.href = '/auth/login';
  };

  if (!user?.is_developer) return null;

  const filteredPkgs = systemInfo?.installed_packages.filter((p) =>
    p.name.toLowerCase().includes(pkgSearch.toLowerCase())
  ) ?? [];

  const isDarkTheme = isDark;
  const cardBase = `rounded-[2rem] border p-6 shadow-xl ${isDarkTheme ? 'bg-slate-900 border-slate-800 text-slate-100' : 'bg-white border-slate-200 text-slate-950'}`;
  const cardSub = `rounded-2xl border p-5 ${isDarkTheme ? 'bg-slate-900 border-slate-800 text-slate-100' : 'bg-white border-slate-200 text-slate-950'}`;
  const text = isDarkTheme ? 'text-slate-100' : 'text-slate-950';
  const subtext = isDarkTheme ? 'text-slate-400' : 'text-slate-500';
  const mutedText = isDarkTheme ? 'text-slate-400' : 'text-slate-500';

  return (
    <section className="space-y-6">
      {/* ── Header Card ── */}
        <div className={cardBase}>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className={`text-sm uppercase tracking-[0.25em] ${subtext}`}>Developer tools</p>
              <h2 className={`mt-3 text-xl font-semibold ${text}`}>Overview</h2>
              <p className={`mt-2 text-sm leading-6 ${subtext}`}>System metrics and active sessions.</p>
            </div>
          </div>
        </div>

        {/* ── Feedback ── */}
        {feedback && (
          <div className={`rounded-2xl px-5 py-3 text-sm font-medium ${feedbackType === 'ok' ? 'bg-green-900/30 border border-green-700 text-green-300' : 'bg-rose-900/30 border border-rose-700 text-rose-300'}`}>
            {feedback}
          </div>
        )}

        {/* ══════════ OVERVIEW ══════════ */}
        {systemInfo && (
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[
                { label: 'Total Users', value: systemInfo.total_users },
                { label: 'Active Tokens', value: systemInfo.total_active_tokens },
                { label: 'Django', value: systemInfo.django_version },
                { label: 'Python', value: systemInfo.python_version.split(' ')[0] },
              ].map((s) => (
                <div key={s.label} className={cardSub}>
                  <p className={`text-xs uppercase tracking-wider ${mutedText}`}>{s.label}</p>
                  <p className="mt-2 text-2xl font-bold">{s.value}</p>
                </div>
              ))}
            </div>

            <div className="grid gap-4 lg:grid-cols-2">
              <div className={cardSub}>
                <p className="text-sm font-semibold mb-4 text-slate-300">System</p>
                {[
                  { label: 'Platform', value: systemInfo.platform },
                  { label: 'Database', value: systemInfo.database },
                  { label: 'Django', value: systemInfo.django_version },
                  { label: 'Python', value: systemInfo.python_version },
                ].map((row) => (
                  <div key={row.label} className="flex items-start gap-3 py-2 border-b border-slate-800 last:border-0">
                    <span className="w-24 text-xs text-gray-500 flex-shrink-0 mt-0.5">{row.label}</span>
                    <code className="text-xs text-slate-300 break-all">{row.value}</code>
                  </div>
                ))}
              </div>

              <div className={cardSub}>
                <div className="flex items-center justify-between mb-4">
                  <p className={`text-sm font-semibold ${mutedText}`}>Active Sessions</p>
                  <button onClick={revokeAllTokens} className="rounded-full border border-rose-800 text-rose-400 hover:bg-rose-900/20 px-3 py-1 text-xs transition">
                    Revoke All
                  </button>
                </div>
                {tokens.length === 0 ? (
                  <p className="text-xs text-gray-500">Tidak ada sesi aktif.</p>
                ) : (
                  <div className="space-y-2">
                    {tokens.map((t) => (
                      <div key={t.token_preview} className={`flex items-center justify-between gap-3 rounded-xl ${isDarkTheme ? 'bg-slate-950 border border-slate-800' : 'bg-white border border-slate-200'} p-3`}>
                        <div>
                          <p className="text-sm font-medium">{t.username}</p>
                          <code className="text-xs text-gray-500">{t.token_preview}</code>
                        </div>
                        <div className="flex items-center gap-2">
                          {t.is_developer && <span className="rounded-full bg-indigo-900/50 border border-indigo-700 px-2 py-0.5 text-xs text-indigo-300">dev</span>}
                          <button onClick={() => revokeUserTokens(t.user_id)} className="text-xs text-rose-400 hover:text-rose-300 transition">Revoke</button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Packages */}
            <div className={cardSub}>
              <div className="flex items-center justify-between mb-4">
                <p className={`text-sm font-semibold ${mutedText}`}>Installed Packages ({systemInfo.installed_packages.length})</p>
                <input
                  className={`rounded-xl px-3 py-1.5 text-xs outline-none transition w-48 ${isDarkTheme ? 'bg-slate-950 border border-slate-800 text-slate-100 focus:border-indigo-500' : 'bg-white border border-slate-200 text-slate-950 focus:border-slate-400'}`}
                  placeholder="Cari package..."
                  value={pkgSearch}
                  onChange={(e) => setPkgSearch(e.target.value)}
                />
              </div>
              <div className="grid gap-1.5 sm:grid-cols-2 lg:grid-cols-3 max-h-64 overflow-y-auto">
                {filteredPkgs.map((p) => (
                  <div key={p.name} className={`flex items-center justify-between rounded-xl ${isDarkTheme ? 'bg-slate-950 border border-slate-800' : 'bg-white border border-slate-200'} px-3 py-2`}>
                    <span className="text-xs text-slate-300">{p.name}</span>
                    <span className="text-xs text-gray-500 font-mono">{p.version}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
    </section>
  );
}