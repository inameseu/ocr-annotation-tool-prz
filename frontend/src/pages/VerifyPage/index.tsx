import { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router';
import { useVerify } from '../../hooks/useAuth';

const inflightVerifications = new Map<string, Promise<unknown>>();

export function VerifyPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const verify = useVerify();
  const token = params.get('token');
  const [status, setStatus] = useState<'idle' | 'pending' | 'error'>('idle');

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    setStatus('pending');

    let promise = inflightVerifications.get(token);
    if (!promise) {
      promise = verify.mutateAsync({ body: { token } });
      inflightVerifications.set(token, promise);
    }

    promise.then(
      () => {
        if (cancelled) return;
        void navigate('/', { replace: true });
      },
      () => {
        if (cancelled) return;
        setStatus('error');
      },
    );

    return () => {
      cancelled = true;
    };
  }, [token, verify, navigate]);

  return (
    <div className="flex h-full items-center justify-center p-4">
      <div className="w-full max-w-sm rounded-lg border border-gray-200 bg-white p-6 text-center shadow-sm">
        {!token && (
          <>
            <p className="text-sm text-red-600">Missing token in URL.</p>
            <Link to="/login" className="mt-3 inline-block text-sm text-blue-600 hover:underline">
              Back to sign in
            </Link>
          </>
        )}
        {token && status === 'pending' && (
          <p className="text-sm text-gray-600">Signing you in…</p>
        )}
        {token && status === 'error' && (
          <>
            <p className="text-sm text-red-600">
              Link is invalid or expired.
            </p>
            <Link to="/login" className="mt-3 inline-block text-sm text-blue-600 hover:underline">
              Request a new link
            </Link>
          </>
        )}
      </div>
    </div>
  );
}
