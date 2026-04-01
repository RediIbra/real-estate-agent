import React, { useEffect, useRef, useState, useCallback } from 'react';
import { authAPI, dashboardAPI, contactsAPI } from '../services/api';

const ACTIVITY_LIMIT = 20;

export default function Dashboard({ onOpenInbox, onOpenSettings }) {
  const [showNoActivity, setShowNoActivity] = useState(true);

  const formatRelativeTime = (value) => {
    if (!value) return 'Just now';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return 'Just now';
    const diffMs = Date.now() - date.getTime();
    if (diffMs < 0) return 'Just now';
    const minutes = Math.floor(diffMs / 60000);
    if (minutes < 1) return 'Just now';
    if (minutes < 60) return `${minutes} min ago`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}h ago`;
    const days = Math.floor(hours / 24);
    const remainingHours = hours % 24;
    if (remainingHours === 0) return `${days}d ago`;
    return `${days}d ${remainingHours}h ago`;
  };

  const [stats, setStats] = useState({
    totalEmails: 0,
    repliesGenerated: 0,
    repliesSent: 0,
    contactsSynced: 0,
  });
  const [recentActivity, setRecentActivity] = useState([]);
  const [activityOffset, setActivityOffset] = useState(0);
  const [activityHasMore, setActivityHasMore] = useState(false);
  const [activityLoadingMore, setActivityLoadingMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [quickActionMessage, setQuickActionMessage] = useState('');
  const [syncingNow, setSyncingNow] = useState(false);
  const [contactsSyncing, setContactsSyncing] = useState(false);
  const [contactsSyncMessage, setContactsSyncMessage] = useState('');
  const activityBottomRef = useRef(null);

  const handleSyncMicrosoftContacts = async () => {
    try {
      setContactsSyncing(true);
      setContactsSyncMessage('');
      const response = await contactsAPI.syncMicrosoftContacts();
      setContactsSyncMessage(`Synced ${response.data.count} contacts from Microsoft 365.`);
    } catch (err) {
      setContactsSyncMessage(err?.response?.data?.detail || 'Failed to sync contacts from Microsoft 365');
    } finally {
      setContactsSyncing(false);
    }
  };

  const loadMoreActivity = useCallback(async (offset) => {
    try {
      setActivityLoadingMore(true);
      const res = await dashboardAPI.getActivity(offset, ACTIVITY_LIMIT);
      const items = res.data?.items || [];
      setRecentActivity((prev) => {
        const existingIds = new Set(prev.map((i) => i.id));
        return [...prev, ...items.filter((i) => !existingIds.has(i.id))];
      });
      setActivityOffset(offset + items.length);
      setActivityHasMore(res.data?.has_more ?? false);
    } catch {
      // silently ignore pagination errors
    } finally {
      setActivityLoadingMore(false);
    }
  }, []);

  useEffect(() => {
    const loadDashboard = async () => {
      try {
        setLoading(true);
        setError('');
        const [statsRes, activityRes] = await Promise.all([
          dashboardAPI.getStats(),
          dashboardAPI.getActivity(0, ACTIVITY_LIMIT),
        ]);
        setStats(statsRes.data?.stats || stats);

        const items = activityRes.data?.items || [];
        setRecentActivity(items);
        setActivityOffset(items.length);
        setActivityHasMore(activityRes.data?.has_more ?? false);
        setShowNoActivity(items.length === 0);
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to load dashboard data');
      } finally {
        setLoading(false);
      }
    };
    loadDashboard();
  }, []);

  // Hide 'No activity yet' after 3 seconds
  useEffect(() => {
    if (recentActivity.length === 0 && showNoActivity) {
      const timer = setTimeout(() => setShowNoActivity(false), 3000);
      return () => clearTimeout(timer);
    }
  }, [recentActivity, showNoActivity]);

  // Intersection observer for infinite scroll on activity list
  useEffect(() => {
    const node = activityBottomRef.current;
    if (!node) return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting && activityHasMore && !activityLoadingMore) {
          loadMoreActivity(activityOffset);
        }
      },
      { threshold: 0.2 }
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [activityHasMore, activityLoadingMore, activityOffset, loadMoreActivity]);

  const getActivityType = (item) => {
    if ((item?.action || '').toLowerCase().includes('deleted email')) return 'delete';
    return item?.type;
  };

  const getActivityDetails = (item) => {
    const details = item?.details || '';
    const normalizedAction = (item?.action || '').toLowerCase();
    if (normalizedAction.includes('deleted email')) {
      if (details.toLowerCase().startsWith('message id:')) return 'Removed from inbox';
      return details || 'Removed from inbox';
    }
    return details;
  };

  const handleSyncNow = async () => {
    try {
      setSyncingNow(true);
      setError('');
      setQuickActionMessage('');
      const response = await authAPI.syncEmailIntegrationNow();
      const message = response?.data?.message || 'Microsoft 365 sync triggered successfully.';
      setQuickActionMessage(message);
      setTimeout(() => setQuickActionMessage(''), 5000);

      const statsResponse = await dashboardAPI.getStats();
      setStats(statsResponse.data?.stats || stats);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to sync Microsoft 365 emails');
    } finally {
      setSyncingNow(false);
    }
  };

  if (loading) {
    return (
      <div className="h-full p-4 md:p-6 overflow-y-auto md:overflow-hidden md:flex md:flex-col md:h-[calc(100vh-8rem)]">
        <div className="flex items-center gap-3 mb-6">
          <div className="animate-spin h-6 w-6 border-2 border-blue-600 border-t-transparent rounded-full"></div>
          <p className="text-gray-700 font-medium">Loading dashboard...</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          {[0, 1, 2, 3].map((item) => (
            <div key={item} className="bg-white p-6 rounded-lg shadow border-l-4 border-gray-200 animate-pulse">
              <div className="h-3 w-24 bg-gray-200 rounded mb-4"></div>
              <div className="h-8 w-14 bg-gray-300 rounded"></div>
            </div>
          ))}
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 md:flex-1 md:min-h-0">
          <div className="bg-white p-6 rounded-lg shadow md:h-full animate-pulse">
            <div className="h-5 w-36 bg-gray-200 rounded mb-5"></div>
            <div className="space-y-4">
              {[0, 1, 2, 3].map((item) => (
                <div key={item} className="border-b pb-3 last:border-b-0">
                  <div className="h-3 w-40 bg-gray-200 rounded mb-2"></div>
                  <div className="h-3 w-28 bg-gray-100 rounded"></div>
                </div>
              ))}
            </div>
          </div>
          <div className="bg-white p-6 rounded-lg shadow md:h-full animate-pulse">
            <div className="h-5 w-28 bg-gray-200 rounded mb-5"></div>
            <div className="space-y-3">
              {[0, 1, 2].map((item) => (
                <div key={item} className="h-10 w-full bg-gray-200 rounded"></div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="h-full p-4 md:p-6 overflow-y-auto md:overflow-hidden md:flex md:flex-col md:h-[calc(100vh-8rem)]">
      <h1 className="text-2xl md:text-3xl font-bold mb-6">AI Email Management Dashboard</h1>
      {error && (
        <div className="mb-6 p-4 rounded bg-red-100 text-red-700">{error}</div>
      )}
      {quickActionMessage && (
        <div className="mb-6 p-4 rounded bg-green-100 text-green-800 flex items-center justify-between">
          <span>{quickActionMessage}</span>
          <button onClick={() => setQuickActionMessage('')} className="ml-4 text-green-800 hover:text-green-900 font-bold text-lg leading-none">&times;</button>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
        <div className="bg-white p-6 rounded-lg shadow border-l-4 border-blue-500">
          <div className="text-gray-600 text-sm">Total Emails</div>
          <div className="text-3xl font-bold text-blue-600">{stats.totalEmails}</div>
        </div>
        <div className="bg-white p-6 rounded-lg shadow border-l-4 border-green-500">
          <div className="text-gray-600 text-sm">Replies Generated</div>
          <div className="text-3xl font-bold text-green-600">{stats.repliesGenerated}</div>
        </div>
        <div className="bg-white p-6 rounded-lg shadow border-l-4 border-purple-500">
          <div className="text-gray-600 text-sm">Replies Sent</div>
          <div className="text-3xl font-bold text-purple-600">{stats.repliesSent}</div>
        </div>
        <div className="bg-white p-6 rounded-lg shadow border-l-4 border-orange-500">
          <div className="text-gray-600 text-sm">Contacts Synced</div>
          <div className="text-3xl font-bold text-orange-600">{stats.contactsSynced}</div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 md:flex-1 md:min-h-0">
        <div className="order-2 md:order-1 bg-white p-6 rounded-lg shadow md:h-full flex flex-col md:min-h-0">
          <h2 className="text-lg font-semibold mb-4">Recent Activity</h2>
          <div className="space-y-3 flex-1 md:overflow-y-auto pr-1">
            {recentActivity.length === 0 && showNoActivity && (
              <p className="text-sm text-gray-500">No activity yet</p>
            )}
            {recentActivity.map((item) => {
              const activityType = getActivityType(item);
              const activityDetails = getActivityDetails(item);
              return (
                <div key={item.id} className="border-b pb-3 last:border-b-0">
                  <div className="flex items-start gap-3">
                    <div className={`w-2 h-2 rounded-full mt-2 ${
                      activityType === 'sync' ? 'bg-blue-500' :
                      activityType === 'ai' ? 'bg-green-500' :
                      activityType === 'sent' ? 'bg-purple-500' :
                      activityType === 'delete' ? 'bg-red-500' : 'bg-gray-500'
                    }`}></div>
                    <div className="flex-1">
                      <p className="text-sm font-medium">{item.action}</p>
                      {activityDetails && (
                        <p className="text-xs text-gray-600">{activityDetails}</p>
                      )}
                      <p className="text-xs text-gray-500">{formatRelativeTime(item.created_at)}</p>
                    </div>
                  </div>
                </div>
              );
            })}
            {activityHasMore && (
              <div ref={activityBottomRef} className="py-2 text-center text-xs text-gray-400">
                {activityLoadingMore ? 'Loading more...' : 'Scroll for more'}
              </div>
            )}
          </div>
        </div>

        <div className="order-1 md:order-2 bg-white p-6 rounded-lg shadow md:h-full flex flex-col">
          <h2 className="text-lg font-semibold mb-4">Quick Actions</h2>
          <div className="flex flex-col gap-2">
            <button
              onClick={handleSyncNow}
              disabled={syncingNow}
              className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700 transition disabled:bg-gray-400"
            >
              {syncingNow ? 'Syncing...' : 'Sync Microsoft 365 Emails'}
            </button>
            <button
              onClick={handleSyncMicrosoftContacts}
              disabled={contactsSyncing}
              className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700 transition disabled:bg-gray-400"
            >
              {contactsSyncing ? 'Syncing...' : 'Sync Microsoft 365 Contacts'}
            </button>
            <button
              onClick={() => onOpenSettings?.()}
              className="w-full bg-purple-600 text-white py-2 rounded hover:bg-purple-700 transition"
            >
              Connect Smartsheet
            </button>
            <button
              onClick={() => onOpenInbox?.()}
              className="w-full bg-green-700 text-white py-2 rounded hover:bg-green-800 transition"
            >
              View All Emails
            </button>
          </div>
          {contactsSyncMessage && (
            <div className="mt-3 p-2 rounded bg-orange-100 text-orange-800">{contactsSyncMessage}</div>
          )}
          <div className="flex-1"></div>
        </div>
      </div>
    </div>
  );
}
