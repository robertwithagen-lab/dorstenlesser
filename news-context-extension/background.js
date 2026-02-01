/**
 * Nieuws Context Extension - Background Service Worker
 *
 * Handelt de communicatie met Claude API af.
 */

// API configuratie
const CLAUDE_API_URL = 'https://api.anthropic.com/v1/messages';
const DEFAULT_MODEL = 'claude-sonnet-4-20250514';

/**
 * Haal de API key op uit storage
 */
async function getApiKey() {
  return new Promise((resolve) => {
    chrome.storage.sync.get(['claudeApiKey'], (result) => {
      resolve(result.claudeApiKey || null);
    });
  });
}

/**
 * Bouw de system prompt voor nieuws context
 */
function buildSystemPrompt() {
  return `Je bent een behulpzame AI-assistent die achtergrondcontext geeft over nieuwsonderwerpen.
Je taak is om de gebruiker te helpen een nieuwsalinea beter te begrijpen door relevante context te geven.

Richtlijnen:
- Geef beknopte maar informatieve context (max 300 woorden)
- Focus op: achtergrond, belangrijke spelers, historische context, en waarom dit belangrijk is
- Wees objectief en neutraal
- Noem eventuele verschillende perspectieven op het onderwerp
- Gebruik duidelijke koppen/secties voor leesbaarheid
- Schrijf in het Nederlands (tenzij de brontekst Engels is)

Format je antwoord met deze secties (indien relevant):
**Achtergrond**: Korte uitleg van het onderwerp
**Belangrijke spelers**: Wie zijn de betrokken partijen
**Historische context**: Relevante voorgeschiedenis
**Waarom belangrijk**: De bredere betekenis/impact
**Verschillende perspectieven**: Verschillende standpunten (indien van toepassing)`;
}

/**
 * Bouw de user prompt
 */
function buildUserPrompt(data) {
  return `Geef achtergrondcontext voor de volgende alinea uit een nieuwsartikel.

**Artikel**: "${data.articleTitle}"
**Bron**: ${data.articleSource}

**Geselecteerde tekst**:
"${data.selectedText}"

Geef relevante achtergrondcontext om deze tekst beter te begrijpen.`;
}

/**
 * Vraag context aan Claude API
 */
async function getContextFromClaude(data) {
  const apiKey = await getApiKey();

  if (!apiKey) {
    throw new Error('API key niet ingesteld. Klik op de extensie-icoon om je Anthropic API key in te voeren.');
  }

  const systemPrompt = buildSystemPrompt();
  const userPrompt = buildUserPrompt(data);

  const response = await fetch(CLAUDE_API_URL, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'x-api-key': apiKey,
      'anthropic-version': '2023-06-01',
      'anthropic-dangerous-direct-browser-access': 'true'
    },
    body: JSON.stringify({
      model: DEFAULT_MODEL,
      max_tokens: 1024,
      system: systemPrompt,
      messages: [
        {
          role: 'user',
          content: userPrompt
        }
      ]
    })
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));

    if (response.status === 401) {
      throw new Error('Ongeldige API key. Controleer je Anthropic API key in de extensie-instellingen.');
    } else if (response.status === 429) {
      throw new Error('Rate limit bereikt. Wacht even en probeer het opnieuw.');
    } else if (response.status === 400) {
      throw new Error('Ongeldige aanvraag: ' + (errorData.error?.message || 'Onbekende fout'));
    } else {
      throw new Error(`API fout (${response.status}): ${errorData.error?.message || 'Onbekende fout'}`);
    }
  }

  const result = await response.json();

  if (result.content && result.content[0] && result.content[0].text) {
    return result.content[0].text;
  }

  throw new Error('Onverwacht API response formaat');
}

/**
 * Message listener voor content script communicatie
 */
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === 'getContext') {
    getContextFromClaude(request.data)
      .then((context) => {
        sendResponse({ success: true, context: context });
      })
      .catch((error) => {
        console.error('Context fout:', error);
        sendResponse({ success: false, error: error.message });
      });

    // Return true om aan te geven dat we async zullen antwoorden
    return true;
  }

  if (request.action === 'testApiKey') {
    testApiKey(request.apiKey)
      .then((result) => {
        sendResponse(result);
      })
      .catch((error) => {
        sendResponse({ success: false, error: error.message });
      });

    return true;
  }
});

/**
 * Test of een API key geldig is
 */
async function testApiKey(apiKey) {
  try {
    const response = await fetch(CLAUDE_API_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'x-api-key': apiKey,
        'anthropic-version': '2023-06-01',
        'anthropic-dangerous-direct-browser-access': 'true'
      },
      body: JSON.stringify({
        model: DEFAULT_MODEL,
        max_tokens: 10,
        messages: [
          {
            role: 'user',
            content: 'Hi'
          }
        ]
      })
    });

    if (response.ok) {
      return { success: true };
    } else if (response.status === 401) {
      return { success: false, error: 'Ongeldige API key' };
    } else {
      const data = await response.json().catch(() => ({}));
      return { success: false, error: data.error?.message || `Fout: ${response.status}` };
    }
  } catch (error) {
    return { success: false, error: 'Netwerkfout: ' + error.message };
  }
}

/**
 * Installatie event
 */
chrome.runtime.onInstalled.addListener((details) => {
  if (details.reason === 'install') {
    console.log('Nieuws Context Extension geïnstalleerd');
    // Open options pagina bij eerste installatie
    chrome.tabs.create({ url: 'popup.html' });
  }
});
