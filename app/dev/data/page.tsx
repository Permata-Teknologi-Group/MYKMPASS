'use client';

import { useEffect, useState } from 'react';
import api from '@/lib/axios';
import axios from 'axios';

interface ApiLog {
  id: number;
  method: string;
  path: string;
  status_code: number;
  duration_ms: number;
  user_id: string | null;
  ip_address: string;
  created_at: string;
}

interface LogStats {
  total_requests: number;
  total_errors: number;
  error_rate: number;
  avg_duration_ms: number;
}

const METHOD_COLOR: Record<string, string> = {
  GET: 'bg-blue-100 text-blue-700',
  POST: 'bg-green-100 text-green-700',
  PUT: 'bg-amber-100 text-amber-700',
  PATCH: 'bg-orange-100 text-orange-700',
  DELETE: 'bg-rose-100 text-rose-700',
};

const STATUS_COLOR = (code: number) => {
  if (code < 300) return 'text-green-400';
  if (code < 400) return 'text-blue-400';
  if (code < 500) return 'text-amber-400';
  return 'text-rose-400';
};

export default function DashboardDataPage({ isDark = false }: { isDark?: boolean }) {
  const [logs, setLogs] = useState<ApiLog[]>([]);
  const [logStats, setLogStats] = useState<LogStats | null>(null);
  const [logMethod, setLogMethod] = useState('');
  const [logStatus, setLogStatus] = useState('');
  const [logPath, setLogPath] = useState('');
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState('');
  const [feedbackType, setFeedbackType] = useState<'ok' | 'err'>('ok');

  const card = `rounded-[2rem] border p-6 shadow-xl ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`;
  const text = isDark ? 'text-slate-100' : 'text-slate-950';
  const subtext = isDark ? 'text-slate-400' : 'text-slate-500';
  const detailText = isDark ? 'text-slate-400' : 'text-slate-500';
  const inputCls = `rounded-xl border outline-none px-3 py-2 text-sm transition focus:ring-2 focus:ring-blue-500 ${isDark ? 'bg-slate-800 border-slate-700 text-slate-100 placeholder-slate-500' : 'bg-white border-slate-300 text-slate-900 placeholder-slate-400'}`;

  const showFeedback = (msg: string, type: 'ok' | 'err' = 'ok') => {
    setFeedback(msg);
    setFeedbackType(type);
    setTimeout(() => setFeedback(''), 5000);
  };

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (logMethod) params.method = logMethod;
      if (logStatus) params.status = logStatus;
      if (logPath) params.path = logPath;

      const [logsRes, statsRes] = await Promise.all([
        api.get('/dev/logs', { params }),
        api.get('/dev/logs/stats'),
      ]);

      setLogs(logsRes.data);
      setLogStats(statsRes.data);
    } catch (err) {
      if (axios.isAxiosError(err)) {
        showFeedback(err.response?.data?.detail ?? 'Gagal memuat logs.', 'err');
      } else {
        showFeedback('Gagal memuat logs.', 'err');
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, [logMethod, logStatus, logPath]);

  const clearLogs = async () => {
    if (!confirm('Clear semua log?')) return;
    try {
      const res = await api.delete('/dev/logs');
      showFeedback(res.data);
      fetchLogs();
    } catch {
      showFeedback('Gagal menghapus logs.', 'err');
    }
  };

  return (
    <section className="space-y-6">
      <div className={`flex flex-col gap-3 sm:flex-row sm:items-center`}>
        <button
          onClick={fetchLogs}
          className={`rounded-full px-4 py-2 text-sm font-semibold transition ${isDark ? 'bg-slate-800 border border-slate-700 text-slate-100 hover:bg-slate-700' : 'bg-white border border-slate-300 text-slate-900 hover:bg-slate-100'}`}
        >
          Refresh
        </button>
        <button
          onClick={clearLogs}
          className={`rounded-full px-4 py-2 text-sm font-semibold transition ${isDark ? 'bg-rose-900/30 border border-rose-700 text-rose-200 hover:bg-rose-900/40' : 'bg-rose-100 border border-rose-300 text-rose-700 hover:bg-rose-200'}`}
        >
          Clear Logs
        </button>
      </div>

      {feedback && (
        <div className={`rounded-2xl px-5 py-3 text-sm font-medium ${feedbackType === 'ok' ? (isDark ? 'bg-emerald-900/30 border border-emerald-700 text-emerald-200' : 'bg-emerald-100 border border-emerald-200 text-emerald-700') : (isDark ? 'bg-rose-900/30 border border-rose-700 text-rose-200' : 'bg-rose-100 border border-rose-300 text-rose-700')}`}>
          {feedback}
        </div>
      )}

      {logStats && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { label: 'Total Requests', value: logStats.total_requests },
            { label: 'Total Errors', value: logStats.total_errors },
            { label: 'Error Rate', value: `${logStats.error_rate}%` },
            { label: 'Avg Duration', value: `${logStats.avg_duration_ms}ms` },
          ].map((item) => (
            <div key={item.label} className={`rounded-2xl border p-4 ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`}>
              <p className={`text-xs uppercase tracking-wider ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>{item.label}</p>
              <p className={`mt-2 text-2xl font-semibold ${isDark ? 'text-slate-100' : 'text-slate-950'}`}>{item.value}</p>
            </div>
          ))}
        </div>
      )}

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <select
          className={`${inputCls} max-w-xs`}
          value={logMethod}
          onChange={(e) => setLogMethod(e.target.value)}
        >
          <option value="">All Methods</option>
          {['GET', 'POST', 'PUT', 'PATCH', 'DELETE'].map((method) => (
            <option key={method} value={method}>{method}</option>
          ))}
        </select>
        <input
          className={`${inputCls} max-w-[10rem]`}
          placeholder="Status"
          value={logStatus}
          onChange={(e) => setLogStatus(e.target.value)}
        />
        <input
          className={`${inputCls} flex-1`}
          placeholder="Filter path..."
          value={logPath}
          onChange={(e) => setLogPath(e.target.value)}
        />
        <button
          onClick={clearLogs}
          className="rounded-full border border-rose-800 bg-rose-900/10 px-4 py-2 text-xs font-semibold text-rose-300 hover:bg-rose-900/20 transition"
        >
          Clear Logs
        </button>
      </div>

      <div className={`rounded-2xl border overflow-x-auto ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`}>
        <table className="min-w-full text-sm font-mono">
          <thead className={`border-b ${isDark ? 'border-slate-800' : 'border-slate-200'}`}>
            <tr className={`text-left uppercase tracking-wider ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
              <th className="p-4">Method</th>
              <th className="p-4">Path</th>
              <th className="p-4">Status</th>
              <th className="p-4">Duration</th>
              <th className="p-4">IP</th>
              <th className="p-4">Time</th>
            </tr>
          </thead>
          <tbody className={`${isDark ? 'divide-y divide-slate-800 bg-slate-950' : 'divide-y divide-slate-200 bg-white'}`}>
            {logs.map((log) => (
              <tr key={log.id} className={isDark ? 'hover:bg-slate-800/50' : 'hover:bg-slate-50'}>
                <td className="p-4">
                  <span className={`inline-flex rounded-full px-2 py-1 text-xs font-semibold ${METHOD_COLOR[log.method] ?? 'bg-slate-800 text-slate-400'}`}>
                    {log.method}
                  </span>
                </td>
                <td className={`p-4 ${detailText} truncate max-w-[18rem]`}>{log.path}</td>
                <td className={`p-4 font-semibold ${STATUS_COLOR(log.status_code)}`}>{log.status_code}</td>
                <td className={`p-4 ${detailText}`}>{log.duration_ms}ms</td>
                <td className={`p-4 ${detailText}`}>{log.ip_address}</td>
                <td className={`p-4 ${detailText}`}>{new Date(log.created_at).toLocaleTimeString('id-ID')}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
