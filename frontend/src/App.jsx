import React, { lazy, Suspense, useState, useEffect } from 'react';
import Login from './pages/Login';
import { authAPI, llmAPI } from './services/api';
import { Inbox, LayoutDashboard, LogOut, Menu, Settings as SettingsIcon, X } from 'lucide-react';

const EmailList = lazy(() => import('./components/EmailList'));
const EmailViewer = lazy(() => import('./components/EmailViewer'));
const ReplyDraft = lazy(() => import('./components/ReplyDraft'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Settings = lazy(() => import('./pages/Settings'));

function App() {
  const [currentPage, setCurrentPage] = useState('dashboard');
  const [selectedEmail, setSelectedEmail] = useState(null);
  const [replyUpdate, setReplyUpdate] = useState(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [draftStateByEmail, setDraftStateByEmail] = useState({});
  const [notifications, setNotifications] = useState([]);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [isMobileView, setIsMobileView] = useState(false);

  const pushNotification = (message, type = 'info') => {
    const id = Date.now() + Math.random();
    setNotifications((prev) => [...prev, { id, message, type }]);
    window.setTimeout(() => {
      setNotifications((prev) => prev.filter((item) => item.id !== id));
    }, 4500);
  };

  const dismissNotification = (id) => {
    setNotifications((prev) => prev.filter((item) => item.id !== id));
  };

  const updateDraftState = (emailId, updater) => {
    if (!emailId) return;
    setDraftStateByEmail((prev) => {
      const current = prev[emailId] || {
        status: 'idle',
        generatedReply: '',
        userReply: '',
        error: '',
      };
      const next = typeof updater === 'function' ? updater(current) : updater;
      return { ...prev, [emailId]: next };
    });
  };

  const handleGenerateDraftForEmail = async (emailPayload) => {
    const emailId = emailPayload?.id;
    if (!emailId) return;

    const existing = draftStateByEmail[emailId];
    if (existing?.status === 'generating') return;

    updateDraftState(emailId, (current) => ({
      ...current,
      status: 'generating',
      error: '',
    }));

    try {
      const response = await llmAPI.generateReply({
        email_id: emailPayload.id,
        email_subject: emailPayload.subject || '',
        email_body: emailPayload.body_text || emailPayload.body || emailPayload.preview || '',
        sender_name: emailPayload.sender_name || '',
        sender_email: emailPayload.sender || '',
      });

      const reply = response?.data?.generated_reply;
      if (!reply) {
        throw new Error('No AI reply returned');
      }

      updateDraftState(emailId, (current) => ({
        ...current,
        status: 'ready',
        generatedReply: reply,
        userReply: current.userReply?.trim() ? current.userReply : reply,
        error: '',
      }));

      pushNotification(`Draft ready for: ${emailPayload.subject || 'No Subject'}`, 'success');
      if ('Notification' in window && Notification.permission === 'granted') {
        new Notification('AI Draft Ready', {
          body: emailPayload.subject || 'A new email draft is ready.',
        });
      }
    } catch (err) {
      const message = err.response?.data?.detail || err.message || 'Failed to generate reply';
      updateDraftState(emailId, (current) => ({
        ...current,
        status: 'error',
        error: message,
      }));
      pushNotification(`Draft failed: ${emailPayload.subject || 'No Subject'}`, 'error');
    }
  };

  const handleDraftReplyChange = (emailId, value) => {
    updateDraftState(emailId, (current) => ({
      ...current,
      userReply: value,
    }));
  };

  const handleClearDraft = (emailId) => {
    updateDraftState(emailId, {
      status: 'idle',
      generatedReply: '',
      userReply: '',
      error: '',
    });
  };

  // Check if user is authenticated on app load
  useEffect(() => {
    const checkAuth = async () => {
      try {
        const token = localStorage.getItem('access_token');
        
        if (token) {
          const response = await authAPI.getCurrentUser();
          
          setUser(response.data);
          setIsAuthenticated(true);

        }
      } catch {
        // Token invalid or expired
        localStorage.removeItem('access_token');
        localStorage.removeItem('user');
        setIsAuthenticated(false);
      } finally {
        setLoading(false);
      }
    };

    checkAuth();
  }, []);

  useEffect(() => {
    // Prevent stale email details from showing when switching pages.
    if (currentPage !== 'emails') {
      setSelectedEmail(null);
    }
  }, [currentPage]);


  useEffect(() => {
    const syncViewport = () => setIsMobileView(window.innerWidth < 768);
    syncViewport();
    window.addEventListener('resize', syncViewport);
    return () => window.removeEventListener('resize', syncViewport);
  }, []);

  useEffect(() => {
    setMobileMenuOpen(false);
  }, [currentPage]);

  const handleSelectEmail = (email) => {
    setSelectedEmail(email);
    setCurrentPage('emails');
  };

  const handleReplySent = (update) => {
    if (!update?.emailId) return;

    setReplyUpdate({ ...update, ts: Date.now() });
    setSelectedEmail((prev) => {
      if (!prev || prev.id !== update.emailId) return prev;
      return {
        ...prev,
        reply_sent: true,
        replied_at: update.repliedAt || prev.replied_at,
        last_reply_content: update.lastReplyContent || prev.last_reply_content,
      };
    });
    updateDraftState(update.emailId, (current) => ({
      ...current,
      status: 'sent',
      generatedReply: '',
      userReply: '',
      error: '',
    }));
  };

  const handleEmailDeleted = (emailId) => {
    setSelectedEmail((prev) => (prev?.id === emailId ? null : prev));
  };

  const handleLogout = async () => {
    try {
      await authAPI.logout();
    } finally {
      // Clear ALL tokens from localStorage
      localStorage.removeItem('access_token');
      localStorage.removeItem('microsoft_access_token');
      localStorage.removeItem('microsoft_refresh_token');
      localStorage.removeItem('user');
      setIsAuthenticated(false);
      setUser(null);
      setCurrentPage('dashboard');
      setDraftStateByEmail({});
      setNotifications([]);
    }
  };

  const handleLoginSuccess = (userData) => {
    setUser(userData);
    setIsAuthenticated(true);
  };

  const navigateTo = (page) => {
    setCurrentPage(page);
    setMobileMenuOpen(false);
  };

  // Show loading state
  if (loading) {
    return (
      <div className="h-screen flex items-center justify-center bg-gray-100">
        <div className="text-center">
          <div className="animate-spin h-12 w-12 border-b-2 border-blue-600 rounded-full mx-auto mb-4"></div>
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  // Show login page if not authenticated
  if (!isAuthenticated) {
    return <Login onLoginSuccess={handleLoginSuccess} />;
  }

  const contentLoadingFallback = (
    <div className="h-full w-full flex items-center justify-center bg-gray-100">
      <div className="animate-spin h-8 w-8 border-b-2 border-blue-600 rounded-full"></div>
    </div>
  );

  return (
    <div className="h-screen flex flex-col bg-gray-100 overflow-hidden">
      {notifications.length > 0 && (
        <div className="fixed top-4 right-4 z-[9999] space-y-2">
          {notifications.map((note) => (
            <div
              key={note.id}
              className={`px-4 py-3 rounded shadow text-sm text-white flex items-start gap-3 ${
                note.type === 'error' ? 'bg-red-600' : note.type === 'success' ? 'bg-green-600' : 'bg-blue-600'
              }`}
            >
              <span className="flex-1">{note.message}</span>
              <button
                type="button"
                onClick={() => dismissNotification(note.id)}
                className="font-semibold leading-none text-white/90 hover:text-white"
                aria-label="Dismiss notification"
                title="Dismiss"
              >
                X
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Header */}
      <header className="bg-white shadow relative z-40">
        <div className="max-w-full px-4 md:px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3 md:gap-4 min-w-0">
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="shrink-0 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-400"
              title="Reload"
            >
              <img
                src="/assets/agent-icon.png"
                alt="Agent Icon"
                className="h-9 w-9 md:h-10 md:w-10 rounded-lg object-cover shadow-sm"
              />
            </button>
            <div className="min-w-0">
              <h1 className="text-lg md:text-2xl font-bold text-gray-900 truncate">MailBotics</h1>
              {user && (
                <p className="md:hidden text-xs text-gray-500 truncate max-w-[180px]">
                  {user.email.split('#')[0].replace(/_([a-z]+)\.com$/, '@$1.com')}
                </p>
              )}
            </div>
            {user && (
              <span className="hidden lg:inline text-sm text-gray-600">
                Welcome, {user.email.split('#')[0].replace(/_([a-z]+)\.com$/, '@$1.com')}
              </span>
            )}
          </div>

          <button
            type="button"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            className="md:hidden px-3 py-2 rounded border border-gray-300 text-gray-700 hover:bg-gray-50"
            aria-label="Toggle menu"
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>

          <nav className="hidden md:flex gap-4 items-center">
            <button
              type="button"
              onClick={() => navigateTo('dashboard')}
              className={`px-4 py-2 rounded transition ${
                currentPage === 'dashboard'
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-700 hover:bg-gray-100'
              }`}
            >
              Dashboard
            </button>
            <button
              type="button"
              onClick={() => navigateTo('emails')}
              className={`px-4 py-2 rounded transition ${
                currentPage === 'emails'
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-700 hover:bg-gray-100'
              }`}
            >
              Inbox
            </button>
            <button
              type="button"
              onClick={() => navigateTo('settings')}
              className={`px-4 py-2 rounded transition ${
                currentPage === 'settings'
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-700 hover:bg-gray-100'
              }`}
            >
              Settings
            </button>
            <div className="border-l border-gray-300 h-6"></div>
            <button
              type="button"
              onClick={handleLogout}
              className="px-4 py-2 rounded bg-red-600 text-white hover:bg-red-700 transition"
            >
              Logout
            </button>
          </nav>
        </div>

      </header>

      {mobileMenuOpen && (
        <div className="md:hidden fixed inset-0 z-50">
          <button
            type="button"
            onClick={() => setMobileMenuOpen(false)}
            className="absolute inset-0 bg-black/35 menu-backdrop-enter"
            aria-label="Close menu overlay"
          ></button>
          <aside className="absolute top-0 left-0 right-0 bg-white shadow-2xl border-b border-gray-200 p-4 menu-sheet-enter">
            <div className="flex items-center justify-between mb-4">
              <p className="font-semibold text-gray-900">Navigation</p>
              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                className="p-2 rounded hover:bg-gray-100"
                aria-label="Close menu"
              >
                <X className="w-5 h-5 text-gray-700" />
              </button>
            </div>
            <div className="space-y-2">
              <button
                type="button"
                onClick={() => navigateTo('dashboard')}
                className={`w-full text-left px-3 py-2 rounded flex items-center gap-2 ${
                  currentPage === 'dashboard' ? 'bg-blue-600 text-white' : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                <LayoutDashboard className="w-4 h-4" />
                Dashboard
              </button>
              <button
                type="button"
                onClick={() => navigateTo('emails')}
                className={`w-full text-left px-3 py-2 rounded flex items-center gap-2 ${
                  currentPage === 'emails' ? 'bg-blue-600 text-white' : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                <Inbox className="w-4 h-4" />
                Inbox
              </button>
              <button
                type="button"
                onClick={() => navigateTo('settings')}
                className={`w-full text-left px-3 py-2 rounded flex items-center gap-2 ${
                  currentPage === 'settings' ? 'bg-blue-600 text-white' : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                <SettingsIcon className="w-4 h-4" />
                Settings
              </button>
              <button
                type="button"
                onClick={handleLogout}
                className="w-full text-left px-3 py-2 rounded bg-red-600 text-white hover:bg-red-700 flex items-center gap-2"
              >
                <LogOut className="w-4 h-4" />
                Logout
              </button>
            </div>
          </aside>
        </div>
      )}

      {/* Main Content */}
      <main className="flex-1 min-h-0 overflow-hidden">
        <Suspense fallback={contentLoadingFallback}>
          {currentPage === 'dashboard' && (
            <Dashboard
              onOpenInbox={() => setCurrentPage('emails')}
              onOpenSettings={() => setCurrentPage('settings')}
            />
          )}

          {currentPage === 'settings' && (
            <div className="h-full overflow-y-auto">
              <Settings />
            </div>
          )}


          {currentPage === 'emails' && (
            isMobileView ? (
              <div className="h-full min-h-0 min-w-0 overflow-hidden">
                {!selectedEmail ? (
                  <EmailList
                    onSelectEmail={handleSelectEmail}
                    replyUpdate={replyUpdate}
                    onEmailDeleted={handleEmailDeleted}
                    draftStateByEmail={draftStateByEmail}
                    isMobile
                  />
                ) : (
                  <div className="h-full min-h-0 flex flex-col overflow-hidden">
                    <div className="px-3 py-2 border-b bg-white">
                      <button
                        type="button"
                        onClick={() => setSelectedEmail(null)}
                        className="px-3 py-1.5 rounded bg-gray-100 text-gray-700 hover:bg-gray-200"
                      >
                        Back to Inbox
                      </button>
                    </div>
                    <div className="flex-1 min-h-0 min-w-0 flex flex-col overflow-hidden">
                      <EmailViewer email={selectedEmail} />
                      <ReplyDraft
                        email={selectedEmail}
                        onReplySent={handleReplySent}
                        draftState={draftStateByEmail[selectedEmail.id]}
                        onGenerateDraft={handleGenerateDraftForEmail}
                        onDraftReplyChange={handleDraftReplyChange}
                        onClearDraft={handleClearDraft}
                      />
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="h-full min-h-0 flex min-w-0 overflow-hidden">
                <EmailList
                  onSelectEmail={handleSelectEmail}
                  replyUpdate={replyUpdate}
                  onEmailDeleted={handleEmailDeleted}
                  draftStateByEmail={draftStateByEmail}
                />
                <div className="flex-1 min-w-0 h-full min-h-0 flex flex-col overflow-hidden">
                  <EmailViewer email={selectedEmail} />
                  {selectedEmail && (
                    <ReplyDraft
                      email={selectedEmail}
                      onReplySent={handleReplySent}
                      draftState={draftStateByEmail[selectedEmail.id]}
                      onGenerateDraft={handleGenerateDraftForEmail}
                      onDraftReplyChange={handleDraftReplyChange}
                      onClearDraft={handleClearDraft}
                    />
                  )}
                </div>
              </div>
            )
          )}
        </Suspense>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t py-4 px-6 text-sm text-gray-600 text-center">
        <p>© {new Date().getFullYear()} Mailbotics — AI-powered email management for real estate professionals</p>
      </footer>
    </div>
  );
}

export default App;
