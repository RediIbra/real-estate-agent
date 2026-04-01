import React, { useMemo, useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';

export default function EmailViewer({ email }) {
  const [loadRemoteImages, setLoadRemoteImages] = useState(false);
  const [headerVisible, setHeaderVisible] = useState(true);
  const [bodyVisible, setBodyVisible] = useState(true);

  const preparedHtml = useMemo(() => {
    const rawHtml = email?.body_html || '';
    if (!rawHtml) return '';
    if (loadRemoteImages) return rawHtml;

    // Block remote image requests by default to avoid tracker pixels and cert errors.
    const parser = new DOMParser();
    const doc = parser.parseFromString(rawHtml, 'text/html');
    doc.querySelectorAll('img').forEach((img) => {
      const src = (img.getAttribute('src') || '').trim();
      if (/^https?:\/\//i.test(src)) {
        img.setAttribute('data-original-src', src);
        img.removeAttribute('src');
        img.setAttribute('alt', img.getAttribute('alt') || 'Remote image blocked');
        img.style.display = 'none';
      }
    });

    return doc.body.innerHTML;
  }, [email?.body_html, loadRemoteImages]);

  if (!email) {
    return (
      <div className="flex-1 min-h-0 min-w-0 flex items-center justify-center text-gray-500 bg-white p-4 text-center">
        Select an email to view details
      </div>
    );
  }

  return (
    <div className={`${bodyVisible ? 'flex-1 min-h-0' : ''} min-w-0 bg-white border-b flex flex-col overflow-hidden`}>
      {/* Header section */}
      <div className="border-b px-4 py-3 md:px-6 md:py-4 bg-white">
        <div className="flex items-start justify-between gap-2">
          <h1 className="text-xl md:text-2xl font-bold break-words flex-1">{email.subject}</h1>
          <button
            type="button"
            onClick={() => setHeaderVisible((prev) => !prev)}
            className="flex items-center gap-1 text-xs px-2 py-1 rounded bg-gray-100 text-gray-600 hover:bg-gray-200 whitespace-nowrap shrink-0 mt-1"
            title={headerVisible ? 'Hide email details' : 'Show email details'}
          >
            {headerVisible ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            {headerVisible ? 'Hide details' : 'Show details'}
          </button>
        </div>

        {headerVisible && (
          <div className="mt-2 text-sm text-gray-600 break-words space-y-1">
            <p><strong>From:</strong> {email.sender}</p>
            <p><strong>To:</strong> {email.recipient}</p>
            <p><strong>Date:</strong> {email.received_at}</p>
          </div>
        )}

        {email.body_html && bodyVisible && (
          <div className="mt-2">
            <button
              type="button"
              onClick={() => setLoadRemoteImages((prev) => !prev)}
              className="text-xs px-3 py-1.5 rounded bg-gray-100 text-gray-700 hover:bg-gray-200"
            >
              {loadRemoteImages ? 'Hide remote images' : 'Load remote images'}
            </button>
          </div>
        )}
      </div>

      {/* Body section */}
      <div className={`${bodyVisible ? 'flex-1 min-h-0' : ''} min-w-0 px-4 py-4 md:p-6 overflow-y-auto overflow-x-hidden`}>
        <div className="flex justify-end mb-2">
          <button
            type="button"
            onClick={() => setBodyVisible((prev) => !prev)}
            className="flex items-center gap-1 text-xs px-2 py-1 rounded bg-gray-100 text-gray-600 hover:bg-gray-200 whitespace-nowrap"
          >
            {bodyVisible ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            {bodyVisible ? 'Hide email content' : 'Show email content'}
          </button>
        </div>
        {bodyVisible && (
          email.body_html ? (
            <div
              className="prose max-w-none break-words text-gray-800 email-html-content overflow-x-hidden"
              dangerouslySetInnerHTML={{ __html: preparedHtml }}
            />
          ) : (
            <div className="max-w-none whitespace-pre-wrap break-words text-gray-800 leading-relaxed">
              {email.body_text || email.body}
            </div>
          )
        )}
      </div>
    </div>
  );
}
