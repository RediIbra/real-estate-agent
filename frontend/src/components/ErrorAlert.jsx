import React from 'react';
import { AlertCircle } from 'lucide-react';

function ErrorAlert({ message, onClose }) {
  if (!message) return null;

  return (
    <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6 flex items-start gap-3">
      <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
      <div className="flex-1">
        <p className="text-red-800 font-semibold">Error</p>
        <p className="text-red-700 text-sm">{message}</p>
      </div>
      {onClose && (
        <button
          onClick={onClose}
          className="text-red-600 hover:text-red-800 font-semibold"
        >
          ✕
        </button>
      )}
    </div>
  );
}

export default ErrorAlert;
