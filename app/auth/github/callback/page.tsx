'use client';

import { useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useAuthStore } from '@/store/auth';
import api from '@/lib/axios';

export default function GithubCallbackPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const setAuth = useAuthStore((s) => s.setAuth);
  const [status, setStatus] = useState<'loading' | 'error'>('loading');
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    const token = searchParams.get('token');
    const error = searchParams.get('error');

    if (error) {
      const messages: Record<string, string> = {
        no_code:      'GitHub tidak mengirim kode.',
        token_failed: 'Gagal mendapatkan token dari GitHub.',
        no_email:     'Email GitHub tidak tersedia atau belum diverifikasi.',
      };
      setErrorMsg(messages[error] ?? 'Login GitHub gagal.');
      setStatus('error');
      return;
    }

    if (!token) {
      setErrorMsg('Token tidak ditemukan.');
      setStatus('error');
      return;
    }

    const fetchUser = async () => {
      try {
        const res = await api.get('/me', {
          headers: { Authorization: `Bearer ${token}` },
        });

        const user = res.data;
        setAuth(user, token, token);

        document.cookie = `token=${token};path=/;max-age=31536000`;
        document.cookie = `user=${user.username};path=/;max-age=31536000`;

        // ── Redirect berdasarkan role ──
        if (user.is_developer) {
          router.replace('/dev');           // ← developer dashboard
        } else {
          router.replace('/dashboard');     // ← seharusnya tidak terjadi via GitHub
        }
      } catch {
        setErrorMsg('Gagal memuat data user.');
        setStatus('error');
      }
    };

    fetchUser();
  }, []);

  if (status === 'error') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900 px-4">
        <div className="w-full max-w-sm text-center space-y-4">
          <div className="text-4xl">⚠️</div>
          <h1 className="text-xl font-semibold text-gray-900 dark:text-white">Login GitHub Gagal</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400">{errorMsg}</p>
          <button
            onClick={() => router.push('/auth/login')}
            className="rounded-full bg-indigo-600 hover:bg-indigo-700 text-white px-6 py-2.5 text-sm font-semibold transition"
          >
            Kembali ke Login
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900">
      <div className="text-center space-y-4">
        <div className="inline-flex h-12 w-12 items-center justify-center rounded-full bg-indigo-100 dark:bg-indigo-900/30">
          <span className="h-5 w-5 rounded-full border-2 border-indigo-600 border-t-transparent animate-spin inline-block" />
        </div>
        <p className="text-sm text-gray-500 dark:text-gray-400">Memproses login GitHub...</p>
      </div>
    </div>
  );
}