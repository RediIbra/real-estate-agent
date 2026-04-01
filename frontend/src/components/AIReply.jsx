import React from 'react';
import { Check, X, Loader2 } from 'lucide-react';

function AIReply({ reply, onChangeReply, onApprove, onReject, loading, isDisabled }) {
  return (
    <div className="p-6">
      <label className="block text-sm font-semibold text-gray-900 mb-3">
        🤖 AI-Suggested Reply
      </label>
      <textarea
        value={reply}
        onChange={(e) => onChangeReply(e.target.value)}
        placeholder="AI will generate reply here..."
        className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-600 resize-none"
        rows="5"
      />
      <div className="flex gap-3 mt-4">
        <button
          onClick={onApprove}
          disabled={loading || isDisabled || !reply.trim()}
          className="flex-1 bg-green-600 hover:bg-green-700 text-white font-semibold py-2 rounded-lg transition disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
          Send Reply
        </button>
        <button
          onClick={onReject}
          disabled={loading}
          className="flex-1 bg-gray-200 hover:bg-gray-300 text-gray-900 font-semibold py-2 rounded-lg transition disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
          <X className="w-4 h-4" />
          Reject
        </button>
      </div>
    </div>
  );
}

export default AIReply;
