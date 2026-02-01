/**
 * Nieuws Context Extension - Content Script
 *
 * Dit script detecteert belangrijke alinea's op nieuwswebsites
 * en maakt ze klikbaar voor context via Claude AI.
 */

(function() {
  'use strict';

  // Configuratie
  const CONFIG = {
    minParagraphLength: 100,  // Minimale lengte voor een "belangrijke" alinea
    minKeywords: 2,           // Minimaal aantal keywords om als belangrijk te markeren
    debounceDelay: 300,       // Debounce voor scroll events
  };

  // Keywords die aangeven dat een alinea belangrijk/complex is
  const IMPORTANCE_KEYWORDS = [
    // Politiek & Overheid
    'regering', 'kabinet', 'minister', 'parlement', 'tweede kamer', 'eerste kamer',
    'verkiezingen', 'coalitie', 'oppositie', 'wetsvoorstel', 'amendement',
    'government', 'parliament', 'congress', 'senate', 'election', 'policy',

    // Economie & Financiën
    'inflatie', 'rente', 'ecb', 'centrale bank', 'beurs', 'aandelen',
    'begrotingstekort', 'staatsschuld', 'economische groei', 'bbp', 'gdp',
    'inflation', 'interest rate', 'federal reserve', 'stock market', 'recession',

    // Internationaal
    'europese unie', 'navo', 'vn', 'verenigde naties', 'sancties', 'verdrag',
    'diplomatic', 'treaty', 'nato', 'united nations', 'sanctions', 'g7', 'g20',

    // Wetenschap & Tech
    'onderzoek', 'studie', 'wetenschappers', 'klimaatverandering', 'ai',
    'kunstmatige intelligentie', 'quantumcomputer', 'vaccin', 'gen-therapie',
    'research', 'study', 'scientists', 'climate change', 'artificial intelligence',

    // Juridisch
    'rechtbank', 'rechtszaak', 'vonnis', 'arrest', 'wet', 'grondwet',
    'court', 'verdict', 'lawsuit', 'constitution', 'legislation', 'supreme court',

    // Conflicten
    'conflict', 'oorlog', 'crisis', 'spanning', 'escalatie', 'wapenstilstand',
    'war', 'crisis', 'tension', 'escalation', 'ceasefire', 'military',

    // Maatschappij
    'hervormingen', 'pensioenen', 'gezondheidszorg', 'onderwijs', 'woningmarkt',
    'reform', 'healthcare', 'education', 'housing crisis', 'immigration'
  ];

  // Site-specifieke selectors voor artikelinhoud
  const SITE_SELECTORS = {
    'nos.nl': 'article p, .article-body p',
    'nu.nl': '.block-content p, article p',
    'rtlnieuws.nl': '.article-body p, .article__body p',
    'ad.nl': '.article__body p, article p',
    'telegraaf.nl': '.article__body p, article p',
    'volkskrant.nl': '.article__body p, article p',
    'nrc.nl': '.article__body p, article p',
    'trouw.nl': '.article__body p, article p',
    'parool.nl': '.article__body p, article p',
    'fd.nl': '.article-body p, article p',
    'bbc.com': 'article p, .article__body p',
    'bbc.co.uk': 'article p, .article__body p',
    'theguardian.com': '.article-body-commercial-selector p, article p',
    'nytimes.com': 'article p, .story-body p',
    'reuters.com': 'article p, .article-body p',
    'cnn.com': '.article__content p, article p',
    'nieuwsblad.be': 'article p, .article-body p',
    'standaard.be': 'article p, .article-body p',
    'hln.be': 'article p, .article-body p',
    'vrt.be': 'article p, .article-body p'
  };

  // Huidige modal referentie
  let currentModal = null;
  let tooltipShown = false;

  /**
   * Bepaal de selector voor de huidige site
   */
  function getSiteSelector() {
    const hostname = window.location.hostname.replace('www.', '');

    for (const [site, selector] of Object.entries(SITE_SELECTORS)) {
      if (hostname.includes(site)) {
        return selector;
      }
    }

    // Fallback voor onbekende sites
    return 'article p, .article p, .content p, main p';
  }

  /**
   * Check of een alinea "belangrijk" genoeg is
   */
  function isImportantParagraph(text) {
    if (text.length < CONFIG.minParagraphLength) {
      return false;
    }

    const lowerText = text.toLowerCase();
    let keywordCount = 0;

    for (const keyword of IMPORTANCE_KEYWORDS) {
      if (lowerText.includes(keyword.toLowerCase())) {
        keywordCount++;
        if (keywordCount >= CONFIG.minKeywords) {
          return true;
        }
      }
    }

    // Ook belangrijk als het cijfers/statistieken bevat
    const hasStatistics = /\d+[,%]|\d+\s*(miljoen|miljard|billion|million|procent|percent)/i.test(text);
    if (hasStatistics && text.length > 150) {
      return true;
    }

    return false;
  }

  /**
   * Markeer belangrijke alinea's
   */
  function markImportantParagraphs() {
    const selector = getSiteSelector();
    const paragraphs = document.querySelectorAll(selector);

    let markedCount = 0;

    paragraphs.forEach((p) => {
      // Skip als al gemarkeerd
      if (p.classList.contains('claude-context-paragraph')) {
        return;
      }

      const text = p.textContent.trim();

      if (isImportantParagraph(text)) {
        p.classList.add('claude-context-paragraph');
        p.setAttribute('data-claude-context', 'true');
        p.addEventListener('click', handleParagraphClick);
        markedCount++;
      }
    });

    // Toon tooltip bij eerste keer
    if (markedCount > 0 && !tooltipShown) {
      showTooltip();
    }

    return markedCount;
  }

  /**
   * Toon introductie tooltip
   */
  function showTooltip() {
    chrome.storage.local.get(['tooltipDismissed'], (result) => {
      if (result.tooltipDismissed) {
        tooltipShown = true;
        return;
      }

      const tooltip = document.createElement('div');
      tooltip.className = 'claude-context-tooltip';
      tooltip.innerHTML = `
        💡 <strong>Nieuws Context actief!</strong><br>
        Klik op gemarkeerde alinea's (paarse highlight bij hover) voor achtergrondinfo via Claude AI.
        <button class="claude-context-tooltip-close">×</button>
      `;

      document.body.appendChild(tooltip);

      // Toon met animatie
      setTimeout(() => tooltip.classList.add('visible'), 100);

      // Sluit button
      tooltip.querySelector('.claude-context-tooltip-close').addEventListener('click', () => {
        tooltip.classList.remove('visible');
        setTimeout(() => tooltip.remove(), 300);
        chrome.storage.local.set({ tooltipDismissed: true });
      });

      // Auto-hide na 8 seconden
      setTimeout(() => {
        if (tooltip.parentNode) {
          tooltip.classList.remove('visible');
          setTimeout(() => tooltip.remove(), 300);
        }
      }, 8000);

      tooltipShown = true;
    });
  }

  /**
   * Handle klik op alinea
   */
  function handleParagraphClick(event) {
    event.preventDefault();
    event.stopPropagation();

    const paragraph = event.currentTarget;
    const text = paragraph.textContent.trim();

    // Haal artikel context op
    const articleTitle = document.querySelector('h1')?.textContent?.trim() ||
                         document.title.split('|')[0].trim();
    const articleSource = window.location.hostname.replace('www.', '');

    // Toon modal met loading
    showContextModal(text, articleTitle, articleSource);

    // Markeer als loading
    paragraph.classList.add('loading');

    // Vraag context aan via background script
    chrome.runtime.sendMessage({
      action: 'getContext',
      data: {
        selectedText: text,
        articleTitle: articleTitle,
        articleSource: articleSource,
        pageUrl: window.location.href
      }
    }, (response) => {
      paragraph.classList.remove('loading');

      if (response && response.success) {
        updateModalContent(response.context);
      } else {
        updateModalError(response?.error || 'Er ging iets mis bij het ophalen van context.');
      }
    });
  }

  /**
   * Toon de context modal
   */
  function showContextModal(selectedText, articleTitle, source) {
    // Verwijder bestaande modal
    if (currentModal) {
      currentModal.remove();
    }

    const modal = document.createElement('div');
    modal.className = 'claude-context-modal';
    modal.innerHTML = `
      <div class="claude-context-modal-content">
        <div class="claude-context-modal-header">
          <h3>🔍 Context via Claude</h3>
          <button class="claude-context-modal-close">×</button>
        </div>
        <div class="claude-context-modal-body">
          <div class="claude-context-selected-text">"${escapeHtml(selectedText.substring(0, 200))}${selectedText.length > 200 ? '...' : ''}"</div>
          <div class="claude-context-loading">
            <div class="claude-context-spinner"></div>
            <span>Claude analyseert de context...</span>
          </div>
        </div>
      </div>
    `;

    document.body.appendChild(modal);
    currentModal = modal;

    // Toon met animatie
    setTimeout(() => modal.classList.add('visible'), 10);

    // Event listeners
    modal.querySelector('.claude-context-modal-close').addEventListener('click', closeModal);
    modal.addEventListener('click', (e) => {
      if (e.target === modal) closeModal();
    });

    // ESC toets
    document.addEventListener('keydown', handleEscKey);
  }

  /**
   * Update modal met context response
   */
  function updateModalContent(context) {
    if (!currentModal) return;

    const body = currentModal.querySelector('.claude-context-modal-body');
    const selectedTextDiv = body.querySelector('.claude-context-selected-text');

    body.innerHTML = '';
    body.appendChild(selectedTextDiv);

    const responseDiv = document.createElement('div');
    responseDiv.className = 'claude-context-response';
    responseDiv.innerHTML = formatContextResponse(context);

    body.appendChild(responseDiv);
  }

  /**
   * Update modal met error
   */
  function updateModalError(error) {
    if (!currentModal) return;

    const loadingDiv = currentModal.querySelector('.claude-context-loading');
    if (loadingDiv) {
      loadingDiv.innerHTML = `
        <div class="claude-context-error">
          <strong>⚠️ Fout:</strong> ${escapeHtml(error)}
          <br><br>
          <small>Tip: Controleer of je API key is ingesteld via de extensie popup.</small>
        </div>
      `;
    }
  }

  /**
   * Format de context response naar HTML
   */
  function formatContextResponse(text) {
    // Basis markdown-achtige formatting
    let html = escapeHtml(text);

    // Headers
    html = html.replace(/^### (.+)$/gm, '<h4>$1</h4>');
    html = html.replace(/^## (.+)$/gm, '<h4>$1</h4>');
    html = html.replace(/^\*\*(.+?)\*\*:/gm, '<h4>$1</h4>');

    // Bold
    html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');

    // Bullet points
    html = html.replace(/^[•\-\*] (.+)$/gm, '<li>$1</li>');
    html = html.replace(/(<li>.*<\/li>\n?)+/g, '<ul>$&</ul>');

    // Numbered lists
    html = html.replace(/^\d+\. (.+)$/gm, '<li>$1</li>');

    // Paragraphs
    html = html.split('\n\n').map(p => {
      if (p.startsWith('<h4>') || p.startsWith('<ul>') || p.startsWith('<li>')) {
        return p;
      }
      return `<p>${p}</p>`;
    }).join('');

    // Cleanup
    html = html.replace(/<p><\/p>/g, '');
    html = html.replace(/\n/g, '<br>');
    html = html.replace(/<br><br>/g, '</p><p>');

    return html;
  }

  /**
   * Sluit de modal
   */
  function closeModal() {
    if (currentModal) {
      currentModal.classList.remove('visible');
      setTimeout(() => {
        if (currentModal) {
          currentModal.remove();
          currentModal = null;
        }
      }, 300);
    }
    document.removeEventListener('keydown', handleEscKey);
  }

  /**
   * Handle ESC toets
   */
  function handleEscKey(event) {
    if (event.key === 'Escape') {
      closeModal();
    }
  }

  /**
   * Escape HTML karakters
   */
  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  /**
   * Debounce functie
   */
  function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
      const later = () => {
        clearTimeout(timeout);
        func(...args);
      };
      clearTimeout(timeout);
      timeout = setTimeout(later, wait);
    };
  }

  /**
   * Initialisatie
   */
  function init() {
    // Wacht tot DOM volledig geladen is
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', () => {
        setTimeout(markImportantParagraphs, 500);
      });
    } else {
      setTimeout(markImportantParagraphs, 500);
    }

    // Hermarkeer bij dynamische content (SPA's)
    const debouncedMark = debounce(markImportantParagraphs, CONFIG.debounceDelay);

    // MutationObserver voor dynamische content
    const observer = new MutationObserver((mutations) => {
      let shouldRecheck = false;
      for (const mutation of mutations) {
        if (mutation.addedNodes.length > 0) {
          shouldRecheck = true;
          break;
        }
      }
      if (shouldRecheck) {
        debouncedMark();
      }
    });

    observer.observe(document.body, {
      childList: true,
      subtree: true
    });

    // Scroll event voor lazy-loaded content
    window.addEventListener('scroll', debouncedMark, { passive: true });

    console.log('📰 Nieuws Context Extension geladen');
  }

  // Start de extensie
  init();
})();
