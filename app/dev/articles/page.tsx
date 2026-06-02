'use client';

import { useEffect, useState } from 'react';
import api from '@/lib/axios';
import axios from 'axios';

interface UserAdmin {
  id: string;
  username: string;
  email: string;
  phone_number: string | null;
  profile_picture: string;
  is_developer: boolean;
  is_staff: boolean;
  is_superuser: boolean;
  is_active: boolean;
  created_at: string;
  last_login: string | null;
}

export default function DashboardArticlesPage({ isDark = false }: { isDark?: boolean }) {
  const [users, setUsers] = useState<UserAdmin[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState('');
  const [feedbackType, setFeedbackType] = useState<'ok' | 'err'>('ok');
  const [resetPasswordResult, setResetPasswordResult] = useState<Record<string, string>>({});

  const card = `rounded-[2rem] border p-6 shadow-xl ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`;
  const text = isDark ? 'text-slate-100' : 'text-slate-950';
  const subtext = isDark ? 'text-slate-400' : 'text-slate-500';
  const detailText = isDark ? 'text-slate-400' : 'text-slate-500';
  const inputCls = `w-full px-4 py-2 rounded-xl border outline-none transition focus:ring-2 focus:ring-blue-500 ${isDark ? 'bg-slate-800 border-slate-700 text-slate-100 placeholder-slate-500' : 'bg-white border-slate-300 text-slate-900 placeholder-slate-400'}`;
  const rowHover = isDark ? 'hover:bg-slate-800/50' : 'hover:bg-slate-50';

  const showFeedback = (msg: string, type: 'ok' | 'err' = 'ok') => {
    setFeedback(msg);
    setFeedbackType(type);
    setTimeout(() => setFeedback(''), 5000);
  };

  const fetchUsers = async (searchQuery = '') => {
    setLoading(true);

    try {
      const res = await api.get('/dev/users', { params: searchQuery ? { search: searchQuery } : {} });
      setUsers(res.data);
    } catch {
      showFeedback('Gagal memuat users.', 'err');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  const updateUserRole = async (userId: string, patch: Partial<UserAdmin>) => {
    try {
      await api.patch(`/dev/users/${userId}`, patch);
      showFeedback('User diperbarui.');
      fetchUsers(search);
    } catch (err) {
      if (axios.isAxiosError(err)) {
        showFeedback(err.response?.data?.detail ?? 'Gagal memperbarui user.', 'err');
      }
    }
  };

  const deleteUser = async (userId: string, username: string) => {
    if (!confirm(`Hapus user "${username}"? Token akan direvoke juga.`)) return;

    try {
      const res = await api.delete(`/dev/users/${userId}`);
      showFeedback(res.data);
      fetchUsers(search);
    } catch (err) {
      if (axios.isAxiosError(err)) {
        showFeedback(err.response?.data?.detail ?? 'Gagal menghapus user.', 'err');
      }
    }
  };

  const resetPassword = async (userId: string) => {
    try {
      const res = await api.post(`/dev/users/${userId}/reset-password`);
      setResetPasswordResult((prev) => ({ ...prev, [userId]: res.data }));
    } catch {
      showFeedback('Gagal reset password.', 'err');
    }
  };

  const revokeUserTokens = async (userId: string) => {
    try {
      const res = await api.delete(`/dev/tokens/${userId}`);
      showFeedback(res.data);
      fetchUsers(search);
    } catch {
      showFeedback('Gagal revoke token.', 'err');
    }
  };

  return (
    <section className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 min-w-0 items-center gap-3">
          <input
            className={`flex-1 ${inputCls}`}
            placeholder="Cari username atau email..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              fetchUsers(e.target.value);
            }}
          />
          <p className={`text-sm ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>{users.length} user</p>
        </div>
      </div>

      {feedback && (
        <div className={`rounded-2xl px-5 py-3 text-sm font-medium ${feedbackType === 'ok' ? (isDark ? 'bg-emerald-900/30 border border-emerald-700 text-emerald-200' : 'bg-emerald-100 border border-emerald-200 text-emerald-700') : (isDark ? 'bg-rose-900/30 border border-rose-700 text-rose-200' : 'bg-rose-100 border border-rose-300 text-rose-700')}`}>
          {feedback}
        </div>
      )}

      <div className={`rounded-2xl border overflow-x-auto shadow-sm ring-1 ${isDark ? 'bg-slate-900 border-slate-800 ring-slate-800' : 'bg-white border-slate-200 ring-slate-200'}`}>
        <table className="min-w-full text-sm">
          <thead className={`border-b ${isDark ? 'border-slate-800 text-slate-400' : 'border-slate-200 text-slate-500'}`}>
            <tr className="text-xs uppercase tracking-wider">
              <th className="p-4 text-left">User</th>
              <th className="p-4 text-left">Email</th>
              <th className="p-4 text-center">Dev</th>
              <th className="p-4 text-center">Staff</th>
              <th className="p-4 text-center">Active</th>
              <th className="p-4 text-left">Joined</th>
              <th className="p-4 text-left">Last Login</th>
              <th className="p-4">Actions</th>
            </tr>
          </thead>
          <tbody className={`divide-y ${isDark ? 'divide-slate-800 bg-slate-950' : 'divide-slate-200 bg-white'}`}>
            {users.map((u) => (
              <tr key={u.id} className={rowHover}>
                <td className="p-4">
                  <div className="flex items-center gap-2">
                    {u.profile_picture ? (
                      <img src={u.profile_picture} alt="" className="h-7 w-7 rounded-full" />
                    ) : (
                      <div className="h-7 w-7 rounded-full bg-indigo-600 flex items-center justify-center text-xs font-bold text-white">
                        {u.username.charAt(0).toUpperCase()}
                      </div>
                    )}
                    <span className={`font-medium ${isDark ? 'text-slate-100' : 'text-slate-950'}`}>{u.username}</span>
                  </div>
                </td>
                <td className={`p-4 ${detailText} text-xs`}>{u.email}</td>
                <td className="p-4 text-center">
                  <button
                    onClick={() => updateUserRole(u.id, { is_developer: !u.is_developer })}
                    className={`rounded-full px-2 py-0.5 text-xs font-semibold transition ${u.is_developer ? 'bg-indigo-900/50 border border-indigo-700 text-indigo-300' : 'bg-slate-800 border border-slate-700 text-slate-400'}`}
                  >
                    {u.is_developer ? 'Yes' : 'No'}
                  </button>
                </td>
                <td className="p-4 text-center">
                  <button
                    onClick={() => updateUserRole(u.id, { is_staff: !u.is_staff })}
                    className={`rounded-full px-2 py-0.5 text-xs font-semibold transition ${u.is_staff ? 'bg-amber-900/30 border border-amber-700 text-amber-300' : 'bg-slate-800 border border-slate-700 text-slate-400'}`}
                  >
                    {u.is_staff ? 'Yes' : 'No'}
                  </button>
                </td>
                <td className="p-4 text-center">
                  <button
                    onClick={() => updateUserRole(u.id, { is_active: !u.is_active })}
                    className={`rounded-full px-2 py-0.5 text-xs font-semibold transition ${u.is_active ? 'bg-green-900/30 border border-green-700 text-green-300' : 'bg-rose-900/30 border border-rose-700 text-rose-300'}`}
                  >
                    {u.is_active ? 'Active' : 'Inactive'}
                  </button>
                </td>
                <td className={`p-4 text-xs ${detailText}`}>{new Date(u.created_at).toLocaleDateString('id-ID')}</td>
                <td className={`p-4 text-xs ${detailText}`}>{u.last_login ? new Date(u.last_login).toLocaleDateString('id-ID') : '—'}</td>
                <td className="p-4">
                  <div className="flex flex-wrap justify-end gap-2">
                    <button
                      onClick={() => resetPassword(u.id)}
                      className="rounded-full px-3 py-1.5 text-xs font-semibold bg-amber-400 text-slate-950 hover:bg-amber-300 transition"
                    >
                      Reset PW
                    </button>
                    <button
                      onClick={() => revokeUserTokens(u.id)}
                      className="rounded-full px-3 py-1.5 text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700 transition"
                    >
                      Revoke
                    </button>
                    <button
                      onClick={() => deleteUser(u.id, u.username)}
                      className="rounded-full px-3 py-1.5 text-xs font-semibold bg-rose-600 text-white hover:bg-rose-700 transition"
                    >
                      Delete
                    </button>
                  </div>
                  {resetPasswordResult[u.id] && (
                    <p className="text-xs text-amber-300 mt-1 font-mono">{resetPasswordResult[u.id]}</p>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {loading && (
          <div className={`p-10 text-center ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
            Memuat users...
          </div>
        )}

        {!loading && users.length === 0 && (
          <div className={`p-10 text-center ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
            Tidak ada user.
          </div>
        )}
      </div>
    </section>
  );
}
