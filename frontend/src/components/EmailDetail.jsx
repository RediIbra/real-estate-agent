import React from 'react';
import { Mail } from 'lucide-react';

function EmailDetail({ email, onClose }) {
  if (!email) {
    return (
      <div className="bg-white rounded-lg shadow p-12 text-center">
        <Mail className="w-12 h-12 mx-auto text-gray-300 mb-4" />
        <p className="text-gray-500">Select an email to view details and AI-suggested reply</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow">
      {/* Email Header */}
      <div className="p-6 border-b">
        <h2 className="text-xl font-semibold text-gray-900">{email.subject}</h2>
        <div className="flex items-center gap-2 mt-3">
          
          <p className="text-sm text-gray-600">
            From: <strong>{email.sender_name || 'Unknown'}</strong>
          </p>
          <p className="text-xs text-gray-500">({email.sender})</p>
        </div>
        <p className="text-xs text-gray-400 mt-2">{email.received_at || 'Date unavailable'}</p>
      </div>
      {/* Email Body */}
      <div className="p-6 bg-gray-50 border-b max-h-64 overflow-y-auto">
        <p className="text-gray-700 whitespace-pre-wrap text-sm leading-relaxed">
          {email.body
            ? email.body
                .split('\n')
                .filter(line =>
                  !/openai api error|openai returned an empty reply|llm connection error|llm returned an empty reply|openai api error|openai error|openai/i.test(line)
                )
                
                .join('\n')
            : 'No body content available'}
        </p>
      </div>

      {/* Email Footer */}
      <div className="p-4 bg-gray-50">
        <button
          onClick={onClose}
          className="text-sm text-gray-600 hover:text-gray-900 font-medium"
        >
          ← Back to inbox
        </button>
      </div>
    </div>
  );
}

export default EmailDetail;
