import { useState, type FormEvent } from 'react';
import { Mail } from 'lucide-react';
import { useLogin } from '../../hooks/useAuth';

export function LoginPage() {
  const [email, setEmail] = useState('');
  const login = useLogin();

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!email) return;
    login.mutate({ body: { email } });
  };

  const sent = login.isSuccess;

  return (
    <div className="flex h-full items-center justify-center p-4">
      <div className="w-full max-w-sm rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
        <h1 className="mb-1 text-lg font-semibold text-gray-900">Sign in</h1>
        <p className="mb-4 text-sm text-gray-500">
          We'll email you a link to sign in.
        </p>

        {sent ? (
          <div className="rounded border border-green-200 bg-green-50 p-3 text-sm text-green-800">
            Check your inbox for <strong>{email}</strong> — we've sent a sign-in link.
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="flex flex-col gap-3">
            <label className="text-sm text-gray-700">
              Email
              <input
                type="email"
                required
                autoFocus
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full rounded border border-gray-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                placeholder="you@example.com"
              />
            </label>
            {login.isError && (
              <p className="text-xs text-red-600">
                Could not send link. Try again.
              </p>
            )}
            <button
              type="submit"
              disabled={login.isPending || !email}
              className="flex items-center justify-center gap-2 rounded bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
            >
              <Mail size={16} />
              {login.isPending ? 'Sending…' : 'Send magic link'}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
