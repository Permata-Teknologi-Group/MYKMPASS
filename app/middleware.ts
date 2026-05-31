import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

export function middleware(request: NextRequest) {
  const token = request.cookies.get('token')?.value;
  const { pathname } = request.nextUrl;

  const isAuthPage = pathname.startsWith('/auth');
  const isDashboard = pathname.startsWith('/dashboard');
  const isDevDashboard = pathname.startsWith('/dev');

  // Belum login → redirect ke login
  if (!token && (isDashboard || isDevDashboard)) {
    return NextResponse.redirect(new URL('/auth/login', request.url));
  }

  // Sudah login → tidak perlu ke auth page
  if (token && isAuthPage) {
    return NextResponse.redirect(new URL('/dashboard', request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ['/dashboard/:path*', '/dev/:path*', '/auth/:path*'],
};