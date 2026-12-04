'use client';

/**
 * This component renders the login page page UI.
 * It takes prepared page state and turns it into the visible screen layout.
 */
import Link from 'next/link';
import { useLoginPage } from '@/hooks/useLoginPage';
import { DEMO_ACCOUNTS, DEMO_MODE, type DemoRole } from '@/lib/demo';

type LoginPageViewProps = {
  page: ReturnType<typeof useLoginPage>;
};

export default function LoginPageView({ page }: LoginPageViewProps) {
  const { email, error, handleSubmit, loading, password, setEmail, setPassword, signInAsDemo } = page;

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-md w-full space-y-8">
        <div>
          <div className="mx-auto h-12 w-12 bg-gradient-to-br from-primary-500 to-primary-700 rounded-lg flex items-center justify-center">
            <span className="text-white font-bold text-xl">L</span>
          </div>
          <h2 className="mt-6 text-center text-3xl font-extrabold text-gray-900">
            Sign in to CoursePro
          </h2>
          <p className="mt-2 text-center text-sm text-gray-600">
            Or{' '}
            <Link href="/auth/register" className="font-medium text-primary-600 hover:text-primary-500">
              create a new account
            </Link>
          </p>
        </div>
        {DEMO_MODE && (
          <div className="rounded-md border border-primary-200 bg-primary-50 p-4">
            <p className="text-sm font-medium text-gray-900">Just looking around?</p>
            <p className="mt-1 text-sm text-gray-600">
              Sign in to a demo account with a sample course. No sign-up needed.
            </p>
            <div className="mt-3 grid grid-cols-2 gap-2">
              {(Object.keys(DEMO_ACCOUNTS) as DemoRole[]).map((role) => (
                <button
                  key={role}
                  type="button"
                  disabled={loading}
                  onClick={() => signInAsDemo(role)}
                  className="rounded-md border border-primary-300 bg-white px-3 py-2 text-sm font-medium text-primary-700 hover:bg-primary-100 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {DEMO_ACCOUNTS[role].label}
                </button>
              ))}
            </div>
          </div>
        )}
        <form className="mt-8 space-y-6" onSubmit={handleSubmit}>
          {error && (
            <div className="rounded-md bg-red-50 p-4">
              <div className="text-sm text-red-800">{error}</div>
            </div>
          )}
          <div className="rounded-md shadow-sm -space-y-px">
            <div>
              <label htmlFor="email" className="sr-only">
                Email address
              </label>
              <input
                id="email"
                name="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                className="appearance-none rounded-none relative block w-full px-3 py-2 border border-gray-300 placeholder-gray-500 text-gray-900 rounded-t-md focus:outline-none focus:ring-primary-500 focus:border-primary-500 focus:z-10 sm:text-sm"
                placeholder="Email address"
              />
            </div>
            <div>
              <label htmlFor="password" className="sr-only">
                Password
              </label>
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                className="appearance-none rounded-none relative block w-full px-3 py-2 border border-gray-300 placeholder-gray-500 text-gray-900 rounded-b-md focus:outline-none focus:ring-primary-500 focus:border-primary-500 focus:z-10 sm:text-sm"
                placeholder="Password"
              />
            </div>
          </div>

          <div>
            <button
              type="submit"
              disabled={loading}
              className="group relative w-full flex justify-center py-2 px-4 border border-transparent text-sm font-medium rounded-md text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? 'Signing in...' : 'Sign in'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
