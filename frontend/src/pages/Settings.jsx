import React, { useEffect, useRef, useState } from 'react';
import PhoneInput from 'react-phone-input-2';
import 'react-phone-input-2/lib/style.css';
import { authAPI, llmAPI, smartsheetAPI } from '../services/api';

const MIN_RESPONSE_LENGTH = 100;
const MAX_RESPONSE_LENGTH = 3000;
const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function Settings() {


  const placeholderHighlightClass = {
    '{reply_tone}': 'bg-blue-100 text-blue-800 border border-blue-200',
    '{max_response_length}': 'bg-purple-100 text-purple-800 border border-purple-200',
    '{signature_instruction}': 'bg-amber-100 text-amber-800 border border-amber-200',
    '{email_subject}': 'bg-emerald-100 text-emerald-800 border border-emerald-200',
    '{sender_name}': 'bg-teal-100 text-teal-800 border border-teal-200',
    '{sender_email}': 'bg-cyan-100 text-cyan-800 border border-cyan-200',
    '{email_content}': 'bg-green-100 text-green-800 border border-green-200',
  };

  const promptPlaceholders = [
    {
      token: '{reply_tone}',
      help: 'Controls writing style used by AI generation.',
      example: 'Example: professional',
      where: 'AI Settings > Reply Tone',
      chipClass: 'border-blue-200 bg-blue-50 text-blue-800',
    },
    {
      token: '{max_response_length}',
      help: 'Caps the response target length before final trimming.',
      example: 'Example: 500',
      where: 'AI Settings > Max Response Length',
      chipClass: 'border-purple-200 bg-purple-50 text-purple-800',
    },
    {
      token: '{signature_instruction}',
      help: 'Tells the model whether to include your configured signature.',
      example: 'Example: Use this exact signature block at the end...',
      where: 'Profile Settings > Signature',
      chipClass: 'border-amber-200 bg-amber-50 text-amber-800',
    },
    {
      token: '{email_subject}',
      help: 'Injects the incoming email subject line into the prompt.',
      example: 'Example: New Listing Inquiry',
      where: 'Auto-filled from selected email',
      chipClass: 'border-green-200 bg-green-50 text-green-800',
    },
    {
      token: '{sender_name}',
      help: 'Injects sender display name to personalize the reply.',
      example: 'Example: John Smith',
      where: 'Auto-filled from selected email',
      chipClass: 'border-green-200 bg-green-50 text-green-800',
    },
    {
      token: '{sender_email}',
      help: 'Injects sender email address for context.',
      example: 'Example: john@example.com',
      where: 'Auto-filled from selected email',
      chipClass: 'border-green-200 bg-green-50 text-green-800',
    },
    {
      token: '{email_content}',
      help: 'Main email body text the AI reads and responds to.',
      example: 'Example: I am interested in scheduling a viewing...',
      where: 'Auto-filled from selected email',
      chipClass: 'border-green-200 bg-green-50 text-green-800',
    },
  ];

  const promptPreviewRef = useRef(null);
  const promptTextareaRef = useRef(null);

  const [activeTab, setActiveTab] = useState('profile');
  const [settings, setSettings] = useState({
    profile: {
      fullName: 'Alex Real Estate Agent',
      email: 'alex@realestateagency.com',
      phone: '',
      title: 'Real Estate Agent',
      company: 'Premier Real Estate Agency',
      signature: ''
    },
    email: {
      gmailConnected: true,
      connectedEmail: 'alex@gmail.com',
      syncFrequency: 'hourly',
      autoSync: true
    },
    ai: {
      llmModel: 'mistral:latest',
      replyTone: 'professional',
      autoGenerateReplies: false,
      maxResponseLength: 500
    },
    smartsheet: {
      connected: false,
      tokenMasked: '',
      apiToken: '',
      sheetId: '',
      autoSyncContacts: true,
      syncFrequency: 'daily'
    },
    notifications: {
      emailNotifications: true,
      notificationFrequency: 'immediate'
    },
        system: {
      appVersion: '0.1.0',
      lastUpdated: '-'
    }
  });

  const [isSaved, setIsSaved] = useState(false);
  const [loadingProfile, setLoadingProfile] = useState(true);
  const [savingProfile, setSavingProfile] = useState(false);
  const [loadingEmailIntegration, setLoadingEmailIntegration] = useState(true);
  const [savingEmailIntegration, setSavingEmailIntegration] = useState(false);
  const [runningEmailAction, setRunningEmailAction] = useState(false);
  const [loadingAISettings, setLoadingAISettings] = useState(true);
  const [savingAISettings, setSavingAISettings] = useState(false);

  const [loadingSmartsheetSettings, setLoadingSmartsheetSettings] = useState(true);
  const [savingSmartsheetSettings, setSavingSmartsheetSettings] = useState(false);
  const [runningSmartsheetAction, setRunningSmartsheetAction] = useState(false);
  const [runningSystemAction, setRunningSystemAction] = useState(false);
  const [llmModels, setLlmModels] = useState([]);
  const [resettingPrompt, setResettingPrompt] = useState(false);
  const [profileErrors, setProfileErrors] = useState({});
  const [error, setError] = useState('');

  useEffect(() => {
    const loadProfile = async () => {
      try {
        setLoadingProfile(true);
        setError('');
        const response = await authAPI.getProfile();
        const profile = response.data?.profile || {};
        const normalizedPhone = (profile.phone || '').replace(/\D/g, '');

        setSettings((prev) => ({
          ...prev,
          profile: {
            fullName: profile.full_name || '',
            email: profile.email || '',
            phone: normalizedPhone,
            title: profile.title || '',
            company: profile.company || '',
            signature: profile.signature || '',
          },
        }));
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to load profile settings');
      } finally {
        setLoadingProfile(false);
      }
    };

    loadProfile();
  }, []);

  useEffect(() => {
    const loadAISettings = async () => {
      try {
        setLoadingAISettings(true);
        setError('');

        const [settingsRes, modelsRes] = await Promise.all([
          llmAPI.getSettings(),
          llmAPI.getModels(),
        ]);

        const aiSettings = settingsRes.data?.settings || {};
        const models = modelsRes.data?.models || [];
        const defaultModel = modelsRes.data?.default_model || 'mistral';
        const installedModels = Array.from(new Set(models.filter(Boolean)));
        const selectedModel = installedModels.includes(aiSettings.llm_model)
          ? aiSettings.llm_model
          : (installedModels.includes(defaultModel) ? defaultModel : (installedModels[0] || defaultModel));

        setLlmModels(installedModels.length ? installedModels : [selectedModel]);
        setSettings((prev) => ({
          ...prev,
          ai: {
            ...prev.ai,
            llmModel: selectedModel,
            replyTone: aiSettings.reply_tone || 'professional',
            autoGenerateReplies: Boolean(aiSettings.auto_generate_replies),
            maxResponseLength: Number(aiSettings.max_response_length || 500),
            promptTemplate: aiSettings.prompt_template || '',
            isCustomPrompt: Boolean(aiSettings.is_custom_prompt),
          },
        }));
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to load AI settings');
      } finally {
        setLoadingAISettings(false);
      }
    };

    loadAISettings();
  }, []);

  useEffect(() => {
    const loadSystemInfo = async () => {
      try {
        const response = await authAPI.getSystemInfo();
        const info = response.data || {};
        const iso = info.last_updated;
        const formatted = iso ? new Date(iso).toLocaleString() : '-';

        setSettings((prev) => ({
          ...prev,
          system: {
            ...prev.system,
            appVersion: info.app_version || prev.system.appVersion,
            lastUpdated: formatted,
          },
        }));
      } catch (err) {
        // Keep local fallback values when system info endpoint is unavailable.
      }
    };

    loadSystemInfo();
  }, []);


  useEffect(() => {
    const loadEmailIntegration = async () => {
      try {
        setLoadingEmailIntegration(true);
        setError('');
        const response = await authAPI.getEmailIntegration();
        const integration = response.data?.integration || {};

        setSettings((prev) => ({
          ...prev,
          email: {
            ...prev.email,
            gmailConnected: Boolean(integration.connected),
            connectedEmail: integration.connected_email || '',
            syncFrequency: integration.sync_frequency || 'hourly',
            autoSync: Boolean(integration.auto_sync),
          },
        }));
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to load email integration settings');
      } finally {
        setLoadingEmailIntegration(false);
      }
    };

    loadEmailIntegration();
  }, []);

  useEffect(() => {
    const loadSmartsheetSettings = async () => {
      try {
        setLoadingSmartsheetSettings(true);
        setError('');
        const response = await smartsheetAPI.getSettings();
        const smartsheet = response.data?.smartsheet || {};

        setSettings((prev) => ({
          ...prev,
          smartsheet: {
            ...prev.smartsheet,
            connected: Boolean(smartsheet.connected),
            tokenMasked: smartsheet.token_masked || '',
            apiToken: '',
            sheetId: smartsheet.sheet_id || '',
            syncFrequency: smartsheet.sync_frequency || 'daily',
            autoSyncContacts: Boolean(smartsheet.auto_sync_contacts),
          },
        }));
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to load Smartsheet settings');
      } finally {
        setLoadingSmartsheetSettings(false);
      }
    };

    loadSmartsheetSettings();
  }, []);

  const handleSave = async () => {
    if (activeTab === 'ai') {
      try {
        setSavingAISettings(true);
        setError('');
        const clampedMaxLength = Math.min(
          MAX_RESPONSE_LENGTH,
          Math.max(MIN_RESPONSE_LENGTH, Number(settings.ai.maxResponseLength || 500)),
        );

        setSettings((prev) => ({
          ...prev,
          ai: {
            ...prev.ai,
            maxResponseLength: clampedMaxLength,
          },
        }));

        await llmAPI.updateSettings({
          llm_model: settings.ai.llmModel,
          reply_tone: settings.ai.replyTone,
          auto_generate_replies: settings.ai.autoGenerateReplies,
          max_response_length: clampedMaxLength,
          prompt_template: settings.ai.promptTemplate || '',
        });
        setIsSaved(true);
        setTimeout(() => setIsSaved(false), 3000);
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to save AI settings');
        setIsSaved(false);
      } finally {
        setSavingAISettings(false);
      }
      return;
    }

    if (activeTab === 'email') {
      try {
        setSavingEmailIntegration(true);
        setError('');
        await authAPI.updateEmailIntegration({
          sync_frequency: settings.email.syncFrequency,
          auto_sync: settings.email.autoSync,
        });
        setIsSaved(true);
        setTimeout(() => setIsSaved(false), 3000);
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to save email integration settings');
        setIsSaved(false);
      } finally {
        setSavingEmailIntegration(false);
      }
      return;
    }


    if (activeTab === 'smartsheet') {
      try {
        setSavingSmartsheetSettings(true);
        setError('');
        const response = await smartsheetAPI.updateSettings({
          api_token: settings.smartsheet.apiToken || undefined,
          sheet_id: settings.smartsheet.sheetId,
          sync_frequency: settings.smartsheet.syncFrequency,
          auto_sync_contacts: settings.smartsheet.autoSyncContacts,
        });

        const smartsheet = response.data?.smartsheet || {};
        setSettings((prev) => ({
          ...prev,
          smartsheet: {
            ...prev.smartsheet,
            connected: Boolean(smartsheet.connected),
            tokenMasked: smartsheet.token_masked || prev.smartsheet.tokenMasked,
            apiToken: '',
            sheetId: smartsheet.sheet_id || prev.smartsheet.sheetId,
            syncFrequency: smartsheet.sync_frequency || prev.smartsheet.syncFrequency,
            autoSyncContacts: Boolean(smartsheet.auto_sync_contacts),
          },
        }));

        setIsSaved(true);
        setTimeout(() => setIsSaved(false), 3000);
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to save Smartsheet settings');
        setIsSaved(false);
      } finally {
        setSavingSmartsheetSettings(false);
      }
      return;
    }

    if (activeTab !== 'profile') {
      setIsSaved(true);
      setTimeout(() => setIsSaved(false), 3000);
      return;
    }

    try {
      setSavingProfile(true);
      setError('');

      const nextProfileErrors = {};
      const fullName = (settings.profile.fullName || '').trim();
      const email = (settings.profile.email || '').trim();
      const phoneDigits = String(settings.profile.phone || '').replace(/\D/g, '');
      const title = (settings.profile.title || '').trim();
      const company = (settings.profile.company || '').trim();

      if (!fullName) nextProfileErrors.fullName = 'Full Name is required.';
      if (!email) nextProfileErrors.email = 'Email is required.';
      else if (!EMAIL_REGEX.test(email)) nextProfileErrors.email = 'Enter a valid email address.';
      if (!phoneDigits) nextProfileErrors.phone = 'Phone is required.';
      if (!title) nextProfileErrors.title = 'Title is required.';
      if (!company) nextProfileErrors.company = 'Company is required.';

      setProfileErrors(nextProfileErrors);
      if (Object.keys(nextProfileErrors).length > 0) {
        setSavingProfile(false);
        return;
      }

      const fullPhone = `+${phoneDigits}`;

      await authAPI.updateProfile({
        full_name: fullName,
        email,
        phone: fullPhone,
        title,
        company,
        signature: settings.profile.signature,
      });
      setProfileErrors({});
      setIsSaved(true);
      setTimeout(() => setIsSaved(false), 3000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save profile settings');
      setIsSaved(false);
    } finally {
      setSavingProfile(false);
    }
  };

  const handleSettingChange = (category, field, value) => {
    setSettings(prev => ({
      ...prev,
      [category]: {
        ...prev[category],
        [field]: value
      }
    }));
  };

  const handleSyncNow = async () => {
    try {
      setRunningEmailAction(true);
      setError('');
      await authAPI.syncEmailIntegrationNow();
      setIsSaved(true);
      setTimeout(() => setIsSaved(false), 3000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to sync emails now');
      setIsSaved(false);
    } finally {
      setRunningEmailAction(false);
    }
  };

  const handleDisconnect = async () => {
    try {
      setRunningEmailAction(true);
      setError('');
      await authAPI.disconnectEmailIntegration();

      localStorage.removeItem('microsoft_access_token');
      localStorage.removeItem('microsoft_refresh_token');

      setSettings((prev) => ({
        ...prev,
        email: {
          ...prev.email,
          gmailConnected: false,
          connectedEmail: '',
        },
      }));

      setIsSaved(true);
      setTimeout(() => setIsSaved(false), 3000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to disconnect Microsoft 365');
      setIsSaved(false);
    } finally {
      setRunningEmailAction(false);
    }
  };

  const handleDisconnectSmartsheet = async () => {
    try {
      setRunningSmartsheetAction(true);
      setError('');
      await smartsheetAPI.disconnect();

      setSettings((prev) => ({
        ...prev,
        smartsheet: {
          ...prev.smartsheet,
          connected: false,
          tokenMasked: '',
          apiToken: '',
          sheetId: '',
        },
      }));

      setIsSaved(true);
      setTimeout(() => setIsSaved(false), 3000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to disconnect Smartsheet');
      setIsSaved(false);
    } finally {
      setRunningSmartsheetAction(false);
    }
  };

  const renderPromptWithHighlights = (text) => {
    const raw = String(text || '');
    if (!raw) {
      return <span className="text-gray-400">Start writing your AI prompt template...</span>;
    }

    const escapedTokens = Object.keys(placeholderHighlightClass)
      .map((token) => token.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
      .join('|');
    const regex = new RegExp(`(${escapedTokens})`, 'g');
    const parts = raw.split(regex);

    return parts.map((part, index) => {
      const highlightClass = placeholderHighlightClass[part];
      if (highlightClass) {
        return (
          <span key={`${part}-${index}`} className={`px-1 rounded ${highlightClass}`}>
            {part}
          </span>
        );
      }
      return <span key={`text-${index}`}>{part}</span>;
    });
  };

  const handlePromptScroll = () => {
    if (!promptPreviewRef.current || !promptTextareaRef.current) return;
    promptPreviewRef.current.scrollTop = promptTextareaRef.current.scrollTop;
    promptPreviewRef.current.scrollLeft = promptTextareaRef.current.scrollLeft;
  };

  const handleResetPromptTemplate = async () => {
    try {
      setResettingPrompt(true);
      setError('');
      const response = await llmAPI.resetPromptTemplate();
      const defaultPrompt = response.data?.prompt_template || '';
      setSettings((prev) => ({
        ...prev,
        ai: {
          ...prev.ai,
          promptTemplate: defaultPrompt,
          isCustomPrompt: false,
        },
      }));
      setIsSaved(true);
      setTimeout(() => setIsSaved(false), 3000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to reset prompt template');
      setIsSaved(false);
    } finally {
      setResettingPrompt(false);
    }
  };

  const handleClearCacheAndCookies = () => {
    try {
      const preserved = {
        access_token: localStorage.getItem('access_token'),
        microsoft_access_token: localStorage.getItem('microsoft_access_token'),
        microsoft_refresh_token: localStorage.getItem('microsoft_refresh_token'),
        user: localStorage.getItem('user'),
      };

      localStorage.clear();
      sessionStorage.clear();

      Object.entries(preserved).forEach(([key, value]) => {
        if (value) localStorage.setItem(key, value);
      });

      document.cookie.split(';').forEach((cookie) => {
        const eqPos = cookie.indexOf('=');
        const name = eqPos > -1 ? cookie.slice(0, eqPos).trim() : cookie.trim();
        if (!name) return;
        document.cookie = `${name}=;expires=Thu, 01 Jan 1970 00:00:00 GMT;path=/`;
      });

      setIsSaved(true);
      setTimeout(() => setIsSaved(false), 3000);
    } catch (err) {
      setError('Failed to clear cache and cookies');
      setIsSaved(false);
    }
  };

  const handleResetDefaults = async () => {
    try {
      setRunningSystemAction(true);
      const response = await authAPI.resetDefaults();
      if (response.data?.success) {
        setError(''); // Always clear error on success
        const reset = response.data?.settings || {};
        setSettings((prev) => {
          const updated = {
            ...prev,
            email: {
              ...prev.email,
              syncFrequency: reset.email?.sync_frequency || 'hourly',
              autoSync: Boolean(reset.email?.auto_sync ?? true),
            },
            ai: {
              ...prev.ai,
              llmModel: reset.ai?.llm_model || prev.ai.llmModel,
              replyTone: reset.ai?.reply_tone || 'professional',
              autoGenerateReplies: Boolean(reset.ai?.auto_generate_replies),
              maxResponseLength: Number(reset.ai?.max_response_length || 500),
              promptTemplate: reset.ai?.prompt_template || prev.ai.promptTemplate,
              isCustomPrompt: Boolean(reset.ai?.is_custom_prompt),
            },
            system: {
              ...prev.system,
            },
          };
          return updated;
        });
        setIsSaved(true);
        setTimeout(() => {
          setIsSaved(false);
        }, 3000);
      } else {
        setError(response.data?.message || 'Failed to reset settings to defaults');
        setIsSaved(false);
      }
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || 'Failed to reset settings to defaults');
      setIsSaved(false);
    } finally {
      setRunningSystemAction(false);
    }
  };

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <h1 className="text-3xl font-bold mb-6">Settings</h1>

      {error && (
        <div className="mb-6 p-4 bg-red-100 text-red-700 rounded">
          {error}
        </div>
      )}

      {!error && isSaved && (
        <div className="m.
        b-6 p-4 bg-green-100 text-green-800 rounded flex items-center gap-2">
          <span>✅</span>
          <span>Settings saved successfully!</span>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        {/* Sidebar Navigation */}
        <div className="md:col-span-1">
          <div className="bg-white rounded-lg shadow p-4 sticky top-6">
            <nav className="space-y-2">
              {[
                { id: 'profile', label: '👤 Profile', icon: '👤' },
                { id: 'email', label: '📧 Email Integration', icon: '📧' },
                { id: 'ai', label: '🤖 AI Settings', icon: '🤖' },
                { id: 'smartsheet', label: '📋 Smartsheet', icon: '📋' },
                { id: 'notifications', label: '🔔 Notifications', icon: '🔔' },
                { id: 'system', label: '⚙️ System', icon: '⚙️' }
              ].map(tab => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`w-full text-left px-4 py-2 rounded transition ${
                    activeTab === tab.id
                      ? 'bg-blue-600 text-white'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </nav>
          </div>
        </div>

        {/* Settings Content */}
        <div className="md:col-span-3">
          <div className="bg-white rounded-lg shadow p-6">
            {/* Profile Settings */}
            {activeTab === 'profile' && (
              <div>
                <h2 className="text-2xl font-semibold mb-6">Profile Settings</h2>
                <div className="mb-4 p-3 rounded border text-sm bg-blue-50 border-blue-200 text-blue-800">
                  <span className="font-medium">Info:</span> The details below are used as your agent's contact information and signature at the end of emails generated by the AI assistant. <br />
                  <span className="font-medium">Email:</span> This email address will appear as the sender in replies generated by the AI assistant.
                </div>
                {loadingProfile ? (
                  <div className="space-y-3 animate-pulse">
                    <div className="h-10 bg-gray-100 rounded"></div>
                    <div className="h-10 bg-gray-100 rounded"></div>
                    <div className="h-10 bg-gray-100 rounded"></div>
                    <div className="h-10 bg-gray-100 rounded"></div>
                    <div className="h-10 bg-gray-100 rounded"></div>
                  </div>
                ) : (
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium mb-2">Full Name *</label>
                    <input
                      type="text"
                      value={settings.profile.fullName}
                      onChange={(e) => {
                        handleSettingChange('profile', 'fullName', e.target.value);
                        setProfileErrors((prev) => ({ ...prev, fullName: '' }));
                      }}
                      className={`w-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600 ${profileErrors.fullName ? 'border-red-400' : ''}`}
                    />
                    {profileErrors.fullName && <p className="text-xs text-red-600 mt-1">{profileErrors.fullName}</p>}
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">Email *</label>
                    <input
                      type="email"
                      value={settings.profile.email}
                      onChange={(e) => {
                        handleSettingChange('profile', 'email', e.target.value);
                        setProfileErrors((prev) => ({ ...prev, email: '' }));
                      }}
                      className={`w-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600 ${profileErrors.email ? 'border-red-400' : ''}`}
                    />
                    {profileErrors.email && <p className="text-xs text-red-600 mt-1">{profileErrors.email}</p>}
                    <p className="text-xs text-blue-700 mt-1">This email will be used as the sender address in replies generated by the AI assistant.</p>
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">Phone *</label>
                    <div className={profileErrors.phone ? 'rounded border border-red-400 p-1' : ''}>
                      <PhoneInput
                        country="us"
                        value={settings.profile.phone}
                        onChange={(value) => {
                          handleSettingChange('profile', 'phone', value || '');
                          setProfileErrors((prev) => ({ ...prev, phone: '' }));
                        }}
                        inputProps={{
                          name: 'phone',
                          required: true,
                        }}
                        containerClass="w-full"
                        inputClass="!w-full !h-[50px] !text-base !pl-14 !border !border-gray-300 !rounded focus:!outline-none focus:!ring-2 focus:!ring-blue-600"
                        buttonClass="!border !border-gray-300 !rounded-l !bg-white"
                        dropdownClass="!text-black"
                        enableSearch
                        disableSearchIcon
                        countryCodeEditable={false}
                        placeholder="Enter phone number"
                      />
                    </div>
                    {profileErrors.phone && <p className="text-xs text-red-600 mt-1">{profileErrors.phone}</p>}
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">Title *</label>
                    <input
                      type="text"
                      value={settings.profile.title}
                      onChange={(e) => {
                        handleSettingChange('profile', 'title', e.target.value);
                        setProfileErrors((prev) => ({ ...prev, title: '' }));
                      }}
                      className={`w-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600 ${profileErrors.title ? 'border-red-400' : ''}`}
                    />
                    {profileErrors.title && <p className="text-xs text-red-600 mt-1">{profileErrors.title}</p>}
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">Company *</label>
                    <input
                      type="text"
                      value={settings.profile.company}
                      onChange={(e) => {
                        handleSettingChange('profile', 'company', e.target.value);
                        setProfileErrors((prev) => ({ ...prev, company: '' }));
                      }}
                      className={`w-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600 ${profileErrors.company ? 'border-red-400' : ''}`}
                    />
                    {profileErrors.company && <p className="text-xs text-red-600 mt-1">{profileErrors.company}</p>}
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">Signature (Optional)</label>
                    <textarea
                      value={settings.profile.signature}
                      onChange={(e) => handleSettingChange('profile', 'signature', e.target.value)}
                      className="w-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600 min-h-[110px]"
                      placeholder="Best regards,\nYour Name\nPhone | Email"
                    />
                  </div>
                </div>
                )}
              </div>
            )}

            {/* Email Integration */}
            {activeTab === 'email' && (
              <div>
                <h2 className="text-2xl font-semibold mb-6">Microsoft 365 Integration</h2>
                {loadingEmailIntegration ? (
                  <div className="space-y-3 animate-pulse">
                    <div className="h-20 bg-gray-100 rounded"></div>
                    <div className="h-10 bg-gray-100 rounded"></div>
                    <div className="h-14 bg-gray-100 rounded"></div>
                  </div>
                ) : (
                <div className="space-y-4">
                  <div className="p-4 bg-blue-50 border border-blue-200 rounded">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-semibold">Microsoft 365 Connection</p>
                        <p className="text-sm text-gray-600">{settings.email.connectedEmail || 'No account connected'}</p>
                      </div>
                      <span className={`px-3 py-1 rounded text-sm ${
                        settings.email.gmailConnected
                          ? 'bg-green-100 text-green-800'
                          : 'bg-gray-200 text-gray-700'
                      }`}>
                        {settings.email.gmailConnected ? '✓ Connected' : 'Not Connected'}
                      </span>
                    </div>
                  </div>

                  <div>
                    <label className="block text-sm font-medium mb-2">Sync Frequency</label>
                    <select
                      value={settings.email.syncFrequency}
                      onChange={(e) => handleSettingChange('email', 'syncFrequency', e.target.value)}
                      className="w-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600"
                    >
                      <option value="realtime">Real-time</option>
                      <option value="hourly">Hourly</option>
                      <option value="daily">Daily</option>
                      <option value="weekly">Weekly</option>
                    </select>
                  </div>

                  <div className="flex items-center justify-between p-4 border rounded">
                    <div>
                      <p className="font-medium">Auto-Sync Emails</p>
                      <p className="text-sm text-gray-600">Automatically sync new emails</p>
                    </div>
                    <button
                      onClick={() => handleSettingChange('email', 'autoSync', !settings.email.autoSync)}
                      className={`px-4 py-2 rounded transition ${
                        settings.email.autoSync
                          ? 'bg-green-600 text-white'
                          : 'bg-gray-300 text-gray-700'
                      }`}
                    >
                      {settings.email.autoSync ? 'ON' : 'OFF'}
                    </button>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    <button
                      onClick={handleSyncNow}
                      disabled={runningEmailAction || !settings.email.gmailConnected}
                      className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700 transition disabled:bg-gray-400"
                    >
                      {runningEmailAction ? 'Working...' : 'Sync Now'}
                    </button>

                    <button
                      onClick={handleDisconnect}
                      disabled={runningEmailAction || !settings.email.gmailConnected}
                      className="w-full bg-red-600 text-white py-2 rounded hover:bg-red-700 transition disabled:bg-gray-400"
                    >
                      {runningEmailAction ? 'Working...' : 'Disconnect Microsoft 365'}
                    </button>
                  </div>

                </div>
                )}
              </div>
            )}

            {/* AI Settings */}
            {activeTab === 'ai' && (
              <div>
                <h2 className="text-2xl font-semibold mb-6">AI & LLM Settings</h2>
                {loadingAISettings ? (
                  <div className="space-y-3 animate-pulse">
                    <div className="h-10 bg-gray-100 rounded"></div>
                    <div className="h-10 bg-gray-100 rounded"></div>
                    <div className="h-16 bg-gray-100 rounded"></div>
                    <div className="h-14 bg-gray-100 rounded"></div>
                  </div>
                ) : (
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium mb-2">LLM Model</label>
                    <select
                      value={settings.ai.llmModel}
                      onChange={(e) => handleSettingChange('ai', 'llmModel', e.target.value)}
                      className="w-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600"
                    >
                      {llmModels.map((model) => (
                        <option key={model} value={model}>{model}</option>
                      ))}
                    </select>
                    <p className="text-xs text-gray-500 mt-1">Model list can be controlled from Admin.</p>
                  </div>

                  <div>
                    <label className="block text-sm font-medium mb-2">Reply Tone</label>
                    <select
                      value={settings.ai.replyTone}
                      onChange={(e) => handleSettingChange('ai', 'replyTone', e.target.value)}
                      className="w-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600"
                    >
                      <option value="professional">Professional</option>
                      <option value="friendly">Friendly</option>
                      <option value="formal">Formal</option>
                      <option value="casual">Casual</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-sm font-medium mb-2">Max Response Length</label>
                    <input
                      type="number"
                      value={settings.ai.maxResponseLength}
                      onChange={(e) => {
                        const numeric = Number(e.target.value || 0);
                        handleSettingChange('ai', 'maxResponseLength', Number.isNaN(numeric) ? 500 : numeric);
                      }}
                      onBlur={(e) => {
                        const numeric = Number(e.target.value || 0);
                        const clamped = Math.min(
                          MAX_RESPONSE_LENGTH,
                          Math.max(MIN_RESPONSE_LENGTH, Number.isNaN(numeric) ? 500 : numeric),
                        );
                        handleSettingChange('ai', 'maxResponseLength', clamped);
                      }}
                      className="w-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600"
                      min={MIN_RESPONSE_LENGTH}
                      max={MAX_RESPONSE_LENGTH}
                    />
                    <p className="text-xs text-gray-500 mt-1">
                      Allowed range: {MIN_RESPONSE_LENGTH} to {MAX_RESPONSE_LENGTH} characters.
                    </p>
                  </div>

                  <div className="flex items-center justify-between p-4 border rounded">
                    <div>
                      <p className="font-medium">Auto-Generate Replies</p>
                      <p className="text-sm text-gray-600">Generate a draft automatically when opening an email</p>
                    </div>
                    <button
                      onClick={() => handleSettingChange('ai', 'autoGenerateReplies', !settings.ai.autoGenerateReplies)}
                      className={`px-4 py-2 rounded transition ${
                        settings.ai.autoGenerateReplies
                          ? 'bg-green-600 text-white'
                          : 'bg-gray-300 text-gray-700'
                      }`}
                    >
                      {settings.ai.autoGenerateReplies ? 'ON' : 'OFF'}
                    </button>
                  </div>

                  <div className="p-4 border rounded bg-gray-50">
                    <div className="mb-3 rounded border border-amber-300 bg-amber-50 px-3 py-2">
                      <p className="text-xs font-semibold text-amber-800">Advanced Configuration</p>
                      <p className="text-xs text-amber-700">
                        This section changes core AI agent behavior.
                      </p>
                    </div>
                    <div className="flex items-center justify-between mb-2">
                      <p className="font-medium">AI Agent Prompt Template</p>
                      <button
                        type="button"
                        onClick={handleResetPromptTemplate}
                        disabled={resettingPrompt}
                        className="px-3 py-1 text-sm rounded bg-gray-200 hover:bg-gray-300 disabled:opacity-50"
                      >
                        {resettingPrompt ? 'Resetting...' : 'Reset to Default'}
                      </button>
                    </div>
                    <p className="text-xs text-gray-600 mb-2">
                      This controls your AI agent behavior for reply generation. Hover placeholders below to see what each token means.
                    </p>
                    <div className="flex flex-wrap gap-2 mb-3">
                      {promptPlaceholders.map((item) => (
                        <span
                          key={item.token}
                          className={`relative group px-2 py-1 rounded border text-[11px] font-mono cursor-help ${item.chipClass || 'border-gray-200 bg-white text-gray-700'}`}
                        >
                          {item.token}
                          <span className="absolute left-0 top-full mt-1 z-20 hidden w-80 rounded-md border bg-gray-900 px-3 py-2 text-[11px] text-white shadow-lg group-hover:block">
                            <span className="block font-semibold mb-1">{item.token}</span>
                            <span className="block text-gray-200">{item.help}</span>
                            <span className="block text-gray-300 mt-1">{item.example}</span>
                            <span className="block text-gray-300 mt-1">Where to change: {item.where}</span>
                          </span>
                        </span>
                      ))}
                    </div>
                    {settings.ai.isCustomPrompt && (
                      <p className="text-xs text-amber-700 mb-2">Custom prompt active.</p>
                    )}
                    <div className="relative">
                      <pre
                        ref={promptPreviewRef}
                        aria-hidden="true"
                        className="w-full min-h-[240px] max-h-[420px] overflow-auto p-3 border rounded font-mono text-xs whitespace-pre-wrap break-words leading-5 bg-white"
                      >
                        {renderPromptWithHighlights(settings.ai.promptTemplate || '')}
                      </pre>
                      <textarea
                        ref={promptTextareaRef}
                        value={settings.ai.promptTemplate || ''}
                        onChange={(e) => handleSettingChange('ai', 'promptTemplate', e.target.value)}
                        onScroll={handlePromptScroll}
                        className="absolute inset-0 w-full h-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600 font-mono text-xs leading-5 bg-transparent text-transparent caret-gray-900 resize-y"
                        spellCheck={false}
                      />
                    </div>
                  </div>
                </div>
                )}
              </div>
            )}

            {/* Smartsheet Settings */}
            {activeTab === 'smartsheet' && (
              <div>
                <h2 className="text-2xl font-semibold mb-6">Smartsheet Integration</h2>
                {loadingSmartsheetSettings ? (
                  <div className="space-y-3 animate-pulse">
                    <div className="h-20 bg-gray-100 rounded"></div>
                    <div className="h-10 bg-gray-100 rounded"></div>
                    <div className="h-10 bg-gray-100 rounded"></div>
                    <div className="h-14 bg-gray-100 rounded"></div>
                  </div>
                ) : (
                  <div className="space-y-4">
                    <div className={`p-4 border rounded ${settings.smartsheet.connected ? 'bg-green-50 border-green-200' : 'bg-gray-50 border-gray-200'}`}>
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-semibold">Smartsheet Status</p>
                          <p className="text-sm text-gray-600">
                            {settings.smartsheet.connected
                              ? `Connected${settings.smartsheet.tokenMasked ? ` (${settings.smartsheet.tokenMasked})` : ''}`
                              : 'Not connected'}
                          </p>
                        </div>
                        <span className={`px-3 py-1 rounded text-sm ${settings.smartsheet.connected ? 'bg-green-100 text-green-800' : 'bg-gray-200 text-gray-700'}`}>
                          {settings.smartsheet.connected ? '✓ Connected' : 'Not Connected'}
                        </span>
                      </div>
                    </div>

                    <div>
                      <label className="block text-sm font-medium mb-2">Smartsheet API Token</label>
                      <input
                        type="password"
                        value={settings.smartsheet.apiToken}
                        onChange={(e) => handleSettingChange('smartsheet', 'apiToken', e.target.value)}
                        className="w-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600"
                        placeholder={settings.smartsheet.connected ? 'Leave blank to keep existing token' : 'Enter Smartsheet API token'}
                      />
                      <p className="text-xs text-gray-500 mt-1">For security, saved tokens are masked and never returned in full.</p>
                    </div>

                    <div>
                      <label className="block text-sm font-medium mb-2">Sheet ID</label>
                      <input
                        type="text"
                        value={settings.smartsheet.sheetId}
                        onChange={(e) => handleSettingChange('smartsheet', 'sheetId', e.target.value)}
                        className="w-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600"
                        placeholder="Example: 1234567890123456"
                      />
                      <p className="text-xs text-gray-500 mt-1">This is the sheet where synced contacts are added/updated by email.</p>
                    </div>

                    <div>
                      <label className="block text-sm font-medium mb-2">Sync Frequency</label>
                      <select
                        value={settings.smartsheet.syncFrequency}
                        onChange={(e) => handleSettingChange('smartsheet', 'syncFrequency', e.target.value)}
                        className="w-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600"
                      >
                        <option value="realtime">Real-time</option>
                        <option value="hourly">Hourly</option>
                        <option value="daily">Daily</option>
                        <option value="weekly">Weekly</option>
                      </select>
                    </div>

                    <div className="flex items-center justify-between p-4 border rounded">
                      <div>
                        <p className="font-medium">Auto-Sync Contacts</p>
                        <p className="text-sm text-gray-600">Automatically sync contacts from Microsoft 365 emails</p>
                      </div>
                      <button
                        onClick={() => handleSettingChange('smartsheet', 'autoSyncContacts', !settings.smartsheet.autoSyncContacts)}
                        className={`px-4 py-2 rounded transition ${
                          settings.smartsheet.autoSyncContacts
                            ? 'bg-green-600 text-white'
                            : 'bg-gray-300 text-gray-700'
                        }`}
                      >
                        {settings.smartsheet.autoSyncContacts ? 'ON' : 'OFF'}
                      </button>
                    </div>

                    <button
                      onClick={handleDisconnectSmartsheet}
                      disabled={runningSmartsheetAction || !settings.smartsheet.connected}
                      className="w-full bg-red-600 text-white py-2 rounded hover:bg-red-700 transition disabled:bg-gray-400"
                    >
                      {runningSmartsheetAction ? 'Working...' : 'Disconnect Smartsheet'}
                    </button>
                  </div>
                )}
              </div>
            )}

            {/* Notifications */}
            {activeTab === 'notifications' && (
              <div>
                <h2 className="text-2xl font-semibold mb-6">Notifications</h2>
                <div className="space-y-4">
                  <div className="flex items-center justify-between p-4 border rounded">
                    <div>
                      <p className="font-medium">Email Notifications</p>
                      <p className="text-sm text-gray-600">Get notified via email</p>
                    </div>
                    <button
                      onClick={() => handleSettingChange('notifications', 'emailNotifications', !settings.notifications.emailNotifications)}
                      className={`px-4 py-2 rounded transition ${
                        settings.notifications.emailNotifications
                          ? 'bg-green-600 text-white'
                          : 'bg-gray-300 text-gray-700'
                      }`}
                    >
                      {settings.notifications.emailNotifications ? 'ON' : 'OFF'}
                    </button>
                  </div>



                  <div>
                    <label className="block text-sm font-medium mb-2">Notification Frequency</label>
                    <select
                      value={settings.notifications.notificationFrequency}
                      onChange={(e) => handleSettingChange('notifications', 'notificationFrequency', e.target.value)}
                      className="w-full p-3 border rounded focus:outline-none focus:ring-2 focus:ring-blue-600"
                    >
                      <option value="immediate">Immediate</option>
                      <option value="hourly">Hourly Digest</option>
                      <option value="daily">Daily Digest</option>
                      <option value="weekly">Weekly Digest</option>
                    </select>
                  </div>
                </div>
              </div>
            )}

            {/* System Settings */}

            {activeTab === 'system' && (
              <div>
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-2xl font-semibold">System Settings</h2>
                </div>
                <div className="space-y-4">
                  <div className="p-4 bg-gray-50 rounded border">
                    <p className="font-medium mb-2">App Information</p>
                    <p className="text-sm text-gray-600">Version: {settings.system.appVersion}</p>
                    <p className="text-sm text-gray-600">Last Updated: {settings.system.lastUpdated}</p>
                  </div>
                  <button
                    onClick={handleClearCacheAndCookies}
                    className="w-full bg-gray-600 text-white py-2 rounded hover:bg-gray-700 transition"
                  >
                    Clear Cache & Cookies
                  </button>
                  <button
                    onClick={handleResetDefaults}
                    disabled={runningSystemAction}
                    className="w-full bg-red-600 text-white py-2 rounded hover:bg-red-700 transition disabled:bg-gray-400"
                  >
                    Reset to Defaults
                  </button>
                </div>
              </div>
            )}

            {/* Save Button (removed for system tab) */}
            {activeTab !== 'system' && (
              <div className="mt-8 pt-6 border-t">
                <button
                  onClick={handleSave}
                  disabled={savingProfile || savingEmailIntegration || savingAISettings || savingSmartsheetSettings}
                  className="bg-blue-600 text-white px-6 py-3 rounded hover:bg-blue-700 transition font-medium"
                >
                  {savingProfile || savingEmailIntegration || savingAISettings || savingSmartsheetSettings ? 'Saving...' : 'Save Settings'}
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
