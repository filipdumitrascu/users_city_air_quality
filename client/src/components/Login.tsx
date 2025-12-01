import React, { useState } from 'react';
import { mockLogin } from '../services/api';

interface LoginProps {
  onLoginSuccess: (user: { email: string; role: string; name: string }) => void;
}

const Login: React.FC<LoginProps> = ({ onLoginSuccess }) => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const result = await mockLogin(email, password);
      if (result.success) {
        onLoginSuccess(result.user);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-primary-500 to-primary-700">
      <div className="card w-full max-w-md">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-800 dark:text-white mb-2">
            CityAirQ
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Air Quality Monitoring System
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label htmlFor="email" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Email
            </label>
            <input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="input-field"
              placeholder="user@cityairq.com"
              required
            />
          </div>

          <div>
            <label htmlFor="password" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Password
            </label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="input-field"
              placeholder="••••••••"
              required
            />
          </div>

          {error && (
            <div className="p-3 bg-red-100 border border-red-400 text-red-700 rounded-lg">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="btn-primary w-full disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? 'Logging in...' : 'Login'}
          </button>
        </form>

        <div className="mt-6 p-4 bg-blue-50 dark:bg-blue-900 rounded-lg">
          <p className="text-sm text-blue-800 dark:text-blue-200 font-semibold mb-2">
            Test Credentials (M2 Demo):
          </p>
          <ul className="text-sm text-blue-700 dark:text-blue-300 space-y-1">
            <li>Email: <code className="bg-blue-100 dark:bg-blue-800 px-2 py-1 rounded">admin@cityairq.com</code></li>
            <li>Password: <code className="bg-blue-100 dark:bg-blue-800 px-2 py-1 rounded">test123</code></li>
          </ul>
          <p className="text-xs text-blue-600 dark:text-blue-400 mt-2">
            Note: M2 uses mock authentication. M3 will integrate Keycloak OAuth2.
          </p>
        </div>
      </div>
    </div>
  );
};

export default Login;
