import { Mail, Loader2 } from 'lucide-react';

function LoginScreen({ onLogin, loading }) {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-600 to-purple-700 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl p-8 max-w-md w-full text-center">
        <Mail className="w-16 h-16 mx-auto mb-6 text-blue-600" />
        <h1 className="text-3xl font-bold text-gray-800 mb-2">Real Estate AI Email</h1>
        <p className="text-gray-600 mb-8">Smart email management with AI-powered replies</p>
        <button
          onClick={onLogin}
          disabled={loading}
          className="w-full bg-gradient-to-r from-blue-600 to-purple-600 text-white font-semibold py-3 rounded-lg hover:shadow-lg transition-all duration-300 disabled:opacity-50 flex items-center justify-center gap-2"
        >
          {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : null}
          Sign in with Microsoft 365
        </button>
        
      </div>
    </div>
  );
}

export default LoginScreen;
