import React, { useState, useEffect, useRef } from 'react';
import { authAPI } from '../services/api';

export default function Login({ onLoginSuccess }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const processedRef = useRef(false);
  const pollTimerRef = useRef(null);

  // Keep onLoginSuccess stable in a ref so closures always get the latest value
  const onLoginSuccessRef = useRef(onLoginSuccess);
  useEffect(() => { onLoginSuccessRef.current = onLoginSuccess; }, [onLoginSuccess]);

  const handleAuthSuccess = (data) => {
    // Guard: only process once (postMessage fast-path + server-side poll may both fire)
    if (processedRef.current) return;
    processedRef.current = true;

    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }

    localStorage.setItem('access_token', data.access_token);
    localStorage.setItem('microsoft_access_token', data.microsoft_access_token);
    localStorage.setItem('microsoft_refresh_token', data.microsoft_refresh_token || '');
    localStorage.setItem('user', JSON.stringify(data.user));

    if (onLoginSuccessRef.current) {
      onLoginSuccessRef.current(data.user);
    }

    window.location.reload();
  };

  // postMessage listener — fast path (works when window.opener is available)
  useEffect(() => {
    const handleMessage = (event) => {
      if (event.data?.type !== 'OAUTH_SUCCESS') return;
      const { data } = event.data;
      if (!data?.access_token) return;
      handleAuthSuccess(data);
    };
    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, []);

  const handleMicrosoft365Login = async () => {
    // Cancel any previous in-flight poll
    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }

    try {
      setLoading(true);
      setError(null);
      processedRef.current = false;

      // Backend returns both the OAuth URL and the state key we poll with
      const response = await authAPI.getMicrosoft365LoginUrl();
      const { auth_url, state } = response.data;

      const width = 500;
      const height = 600;
      const left = window.screenX + (window.outerWidth - width) / 2;
      const top = window.screenY + (window.outerHeight - height) / 2;

      const popup = window.open(
        auth_url,
        'Microsoft365Login',
        `width=${width},height=${height},left=${left},top=${top}`
      );

      if (!popup) {
        setError('Popup was blocked. Please allow popups for this site and try again.');
        setLoading(false);
        return;
      }

      const startTime = Date.now();
      const MAX_WAIT_MS = 5 * 60 * 1000; // 5-minute timeout

      // Primary method: poll the backend every second for tokens keyed by `state`.
      // This is reliable even when window.opener is cleared by the browser during
      // cross-origin OAuth redirects (the postMessage fast-path above handles the
      // lucky case where window.opener works, but we never depend on it).
      pollTimerRef.current = setInterval(async () => {
        if (processedRef.current) {
          // postMessage fast-path already handled it
          clearInterval(pollTimerRef.current);
          pollTimerRef.current = null;
          return;
        }

        if (Date.now() - startTime > MAX_WAIT_MS) {
          clearInterval(pollTimerRef.current);
          pollTimerRef.current = null;
          setLoading(false);
          setError('Login timed out. Please try again.');
          return;
        }

        try {
          const pollRes = await authAPI.pollAuth(state);
          if (pollRes.data?.status === 'complete') {
            clearInterval(pollTimerRef.current);
            pollTimerRef.current = null;
            handleAuthSuccess(pollRes.data.data);
            return;
          }
        } catch (_) {
          // Network hiccup — keep polling until timeout
        }
      }, 1000);

    } catch (err) {
      setLoading(false);
      setError('Failed to get login URL: ' + (err.response?.data?.detail || err.message));
    }
  };

  // Clean up poll timer on unmount
  useEffect(() => {
    return () => {
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
    };
  }, []);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-500 to-blue-700">
      <div className="bg-white p-8 rounded-lg shadow-2xl w-full max-w-md">
        <div className="flex justify-center mb-4">
          <img
            src="/assets/agent-icon.png"
            alt="Agent Icon"
            className="h-16 w-16 rounded-xl object-cover shadow"
          />
        </div>
        <h1 className="text-3xl font-bold mb-2 text-center text-gray-900">
          MailBotics
        </h1>
        <p className="text-center text-blue-700 font-semibold mb-1">Your AI Email Manager</p>
        <p className="text-center text-gray-600 mb-8">Sign in with Microsoft 365</p>

        {error && (
          <div className="mb-4 p-4 bg-red-100 text-red-700 rounded-lg border border-red-400">
            {error}
          </div>
        )}

        <button
          onClick={handleMicrosoft365Login}
          disabled={loading}
          className="w-full bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 disabled:from-gray-400 disabled:to-gray-400 text-white font-bold py-3 px-4 rounded-lg transition duration-200 flex items-center justify-center gap-2"
        >
          {loading ? (
            <>
              <div className="animate-spin h-5 w-5 border-2 border-white border-t-transparent rounded-full"></div>
              Connecting...
            </>
          ) : (
            <>
              <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                <path d="M10 0C4.5 0 0 4.5 0 10s4.5 10 10 10 10-4.5 10-10S15.5 0 10 0z" />
              </svg>
              Login with Microsoft 365
            </>
          )}
        </button>

        <p className="text-xs text-gray-500 mt-6 text-center">
          Your Microsoft 365 credentials are secure. We never store your password.
        </p>
      </div>
    </div>
  );
}
