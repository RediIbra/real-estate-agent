import React, { useState, useEffect, useRef, useCallback } from 'react';
import { emailAPI } from '../services/api';
import { Trash2 } from 'lucide-react';

export default function EmailList({ onSelectEmail, replyUpdate, onEmailDeleted, draftStateByEmail = {}, isMobile = false }) {
    const [search, setSearch] = useState("");
  const [emails, setEmails] = useState([]);
  const [totalInboxCount, setTotalInboxCount] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [error, setError] = useState(null);
  const [hasMore, setHasMore] = useState(true);
  const [offset, setOffset] = useState(0);
  const limit = 10;
  const loadMoreRef = useRef(null);

  useEffect(() => {
    loadEmails(true);
  }, []);

  useEffect(() => {
    if (!replyUpdate?.emailId) return;
    setEmails((prev) =>
      prev.map((item) =>
        item.id === replyUpdate.emailId
          ? {
              ...item,
              reply_sent: true,
              replied_at: replyUpdate.repliedAt || item.replied_at,
              last_reply_content: replyUpdate.lastReplyContent || item.last_reply_content,
            }
          : item
      )
    );
  }, [replyUpdate]);

  const loadEmails = async (reset = false) => {
    try {
      if (reset) {
        setLoading(true);
      } else {
        setLoadingMore(true);
      }
      setError(null);
      
      const microsoftToken = localStorage.getItem('microsoft_access_token');
      
      if (!microsoftToken) {
        setError('Microsoft token missing. Please log in again.');
        return;
      }

      const currentOffset = reset ? 0 : offset;
      const response = await emailAPI.listEmails({ limit, offset: currentOffset });

      if (reset) {
        try {
          const countsResponse = await emailAPI.getCounts();
          if (countsResponse.data?.success) {
            setTotalInboxCount(countsResponse.data.microsoft_inbox_total);
          }
        } catch {
        }
      }

      if (response.data.success) {
        const page = response.data.emails || [];
        if (reset) {
          setEmails(page);
          setOffset(page.length);
        } else {
          setEmails((prev) => {
            const existingIds = new Set(prev.map((item) => item.id));
            const merged = [...prev];
            page.forEach((item) => {
              if (!existingIds.has(item.id)) merged.push(item);
            });
            return merged;
          });
          setOffset((prev) => prev + page.length);
        }
        setHasMore(Boolean(response.data.has_more));
      } else {
        setError('Failed to load emails');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'An unexpected error occurred');
    } finally {
      if (reset) {
        setLoading(false);
      } else {
        setLoadingMore(false);
      }
    }
  };

  const handleLoadMore = useCallback(() => {
    if (!loading && !loadingMore && hasMore) {
      loadEmails(false);
    }
  }, [loading, loadingMore, hasMore, offset]);

  useEffect(() => {
    const node = loadMoreRef.current;
    if (!node) return;

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) {
          handleLoadMore();
        }
      },
      { threshold: 0.2 }
    );

    observer.observe(node);
    return () => observer.disconnect();
  }, [handleLoadMore]);

  const formatDate = (dateString) => {
    if (!dateString) return '';
    const date = new Date(dateString);
    const today = new Date();
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);

    if (date.toDateString() === today.toDateString()) {
      return date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
    } else if (date.toDateString() === yesterday.toDateString()) {
      return 'Yesterday';
    } else {
      return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
    }
  };

  const openDeleteConfirm = (email, event) => {
    event.stopPropagation();
    setDeleteTarget(email);
  };

  const handleDeleteConfirmed = async () => {
    if (!deleteTarget?.id) return;

    try {
      setDeleting(true);
      setError(null);

      const response = await emailAPI.deleteEmail(deleteTarget.id);
      if (!response?.data?.success) {
        throw new Error(response?.data?.message || 'Failed to delete email');
      }

      setEmails((prev) => prev.filter((item) => item.id !== deleteTarget.id));
      if (typeof totalInboxCount === 'number') {
        setTotalInboxCount(Math.max(0, totalInboxCount - 1));
      }

      if (onEmailDeleted) {
        onEmailDeleted(deleteTarget.id);
      }
      setDeleteTarget(null);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Failed to delete email');
    } finally {
      setDeleting(false);
    }
  };

  const shellClass = isMobile
    ? 'w-full h-full bg-white flex flex-col'
    : 'w-80 h-full border-r bg-white flex flex-col';

  if (loading) {
    return (
      <div className={`${shellClass} items-center justify-center`}>
        <div className="animate-spin h-8 w-8 border-b-2 border-blue-600 rounded-full"></div>
        <p className="text-gray-600 mt-3 text-sm">Loading emails...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className={`${shellClass} p-4`}>
        <h2 className="text-lg font-semibold mb-4">Inbox</h2>
        <div className="text-red-600 text-sm p-4 bg-red-50 rounded">
          {error}
        </div>
        <button
          onClick={loadEmails}
          className="mt-4 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
        >
          Retry
        </button>
      </div>
    );
  }

  // Filter emails by search
  const filteredEmails = emails.filter(email => {
    const q = search.toLowerCase();
    return (
      email.subject?.toLowerCase().includes(q) ||
      email.sender_name?.toLowerCase().includes(q) ||
      email.sender?.toLowerCase().includes(q) ||
      email.preview?.toLowerCase().includes(q)
    );
  });

  return (
    <div className={shellClass}>
      <div className="p-4 border-b">
        <h2 className="text-lg font-semibold">
          Inbox ({totalInboxCount ?? emails.length})
        </h2>
        <input
          type="text"
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="Search emails..."
          className="mt-2 w-full px-2 py-1 border rounded text-sm"
        />
      </div>

      <div className="flex-1 overflow-y-auto">
        {filteredEmails.length === 0 ? (
          <div className="p-4 text-center text-gray-500">
            <p>No emails found</p>
            <button
              onClick={() => loadEmails(true)}
              className="mt-4 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 text-sm"
            >
              Refresh
            </button>
          </div>
        ) : (
          filteredEmails.map((email) => (
            <div
              key={email.id}
              onClick={() => onSelectEmail(email)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' || event.key === ' ') {
                  event.preventDefault();
                  onSelectEmail(email);
                }
              }}
              role="button"
              tabIndex={0}
              className={`w-full p-4 border-b hover:bg-gray-50 text-left transition ${
                email.reply_sent ? 'bg-green-50/50' : ''
              }`}
            >
              <div className="flex items-start gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <p className="font-semibold text-sm truncate">
                      {email.sender_name || email.sender}
                    </p>
                    {draftStateByEmail[email.id]?.status === 'generating' && (
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-blue-100 text-blue-700 border border-blue-200">
                        Generating...
                      </span>
                    )}
                    {draftStateByEmail[email.id]?.status === 'ready' && !email.reply_sent && (
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-100 text-amber-700 border border-amber-200">
                        Draft Ready
                      </span>
                    )}
                    {draftStateByEmail[email.id]?.status === 'error' && (
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-red-100 text-red-700 border border-red-200">
                        Draft Failed
                      </span>
                    )}
                    {email.reply_sent && (
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-green-100 text-green-700 border border-green-200">
                        Replied
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-gray-600 truncate">
                    {email.subject}
                  </p>
                  <p className="text-xs text-gray-500 truncate mt-1">
                    {email.preview}
                  </p>
                </div>
                <div className="flex flex-col items-end gap-2">
                  <span className="text-xs text-gray-400 whitespace-nowrap">
                    {formatDate(email.received_at)}
                  </span>
                  <button
                    type="button"
                    onClick={(event) => openDeleteConfirm(email, event)}
                    className="p-1 rounded text-gray-400 hover:text-red-600 hover:bg-red-50"
                    title="Delete email"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          ))
        )}
        {hasMore && (
          <div ref={loadMoreRef} className="p-4 text-center text-xs text-gray-500">
            {loadingMore ? 'Loading more emails...' : 'Scroll to load more'}
          </div>
        )}
      </div>

      <div className="p-4 border-t">
        <button
          onClick={() => loadEmails(true)}
          className="w-full px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 text-sm"
        >
          Refresh Emails
        </button>
      </div>

      {deleteTarget && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg shadow-xl max-w-md w-full p-5">
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Confirm Deletion</h3>
            <p className="text-sm text-gray-600 mb-4">
              Delete this email from your inbox?
            </p>
            <div className="border rounded p-3 bg-gray-50 mb-4">
              <p className="text-sm font-semibold truncate">{deleteTarget.subject || '(No Subject)'}</p>
              <p className="text-xs text-gray-500 truncate mt-1">From: {deleteTarget.sender_name || deleteTarget.sender}</p>
            </div>
            <div className="flex gap-2 justify-end">
              <button
                onClick={() => setDeleteTarget(null)}
                disabled={deleting}
                className="px-4 py-2 rounded bg-gray-200 text-gray-800 hover:bg-gray-300 disabled:opacity-50"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteConfirmed}
                disabled={deleting}
                className="px-4 py-2 rounded bg-red-600 text-white hover:bg-red-700 disabled:opacity-50"
              >
                {deleting ? 'Deleting...' : 'Delete'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
