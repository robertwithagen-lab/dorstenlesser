/**
 * Nieuws Context Extension - Popup Script
 *
 * Beheert de API key configuratie.
 */

document.addEventListener('DOMContentLoaded', () => {
  const apiKeyInput = document.getElementById('apiKey');
  const saveBtn = document.getElementById('saveBtn');
  const status = document.getElementById('status');

  // Laad bestaande API key
  chrome.storage.sync.get(['claudeApiKey'], (result) => {
    if (result.claudeApiKey) {
      // Toon gemaskeerde key
      apiKeyInput.value = maskApiKey(result.claudeApiKey);
      apiKeyInput.dataset.hasKey = 'true';
      apiKeyInput.classList.add('valid');
      showStatus('API key is geconfigureerd', 'success');
    }
  });

  // Focus handler - clear masked key
  apiKeyInput.addEventListener('focus', () => {
    if (apiKeyInput.dataset.hasKey === 'true') {
      apiKeyInput.value = '';
      apiKeyInput.type = 'text';
      apiKeyInput.placeholder = 'Voer nieuwe API key in of laat leeg om huidige te behouden...';
    }
  });

  // Blur handler
  apiKeyInput.addEventListener('blur', () => {
    if (apiKeyInput.value === '' && apiKeyInput.dataset.hasKey === 'true') {
      chrome.storage.sync.get(['claudeApiKey'], (result) => {
        if (result.claudeApiKey) {
          apiKeyInput.value = maskApiKey(result.claudeApiKey);
          apiKeyInput.type = 'password';
          apiKeyInput.placeholder = 'Voer je Anthropic API key in...';
        }
      });
    }
  });

  // Save button handler
  saveBtn.addEventListener('click', async () => {
    const apiKey = apiKeyInput.value.trim();

    // Als leeg en er is al een key, doe niets
    if (!apiKey && apiKeyInput.dataset.hasKey === 'true') {
      showStatus('Huidige API key behouden', 'info');
      return;
    }

    // Valideer key format
    if (!apiKey) {
      showStatus('Voer een API key in', 'error');
      apiKeyInput.classList.add('invalid');
      return;
    }

    if (!apiKey.startsWith('sk-ant-')) {
      showStatus('Ongeldige key format. Anthropic keys beginnen met "sk-ant-"', 'error');
      apiKeyInput.classList.add('invalid');
      return;
    }

    // Test de key
    saveBtn.disabled = true;
    saveBtn.innerHTML = '<span class="loading"></span>Testen...';
    apiKeyInput.classList.remove('valid', 'invalid');

    try {
      const response = await chrome.runtime.sendMessage({
        action: 'testApiKey',
        apiKey: apiKey
      });

      if (response.success) {
        // Sla key op
        chrome.storage.sync.set({ claudeApiKey: apiKey }, () => {
          apiKeyInput.classList.add('valid');
          apiKeyInput.dataset.hasKey = 'true';
          apiKeyInput.value = maskApiKey(apiKey);
          apiKeyInput.type = 'password';
          showStatus('API key opgeslagen en geverifieerd!', 'success');
        });
      } else {
        apiKeyInput.classList.add('invalid');
        showStatus(response.error || 'API key test mislukt', 'error');
      }
    } catch (error) {
      apiKeyInput.classList.add('invalid');
      showStatus('Fout bij testen: ' + error.message, 'error');
    }

    saveBtn.disabled = false;
    saveBtn.textContent = 'Opslaan & Testen';
  });

  // Enter key handler
  apiKeyInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
      saveBtn.click();
    }
  });
});

/**
 * Maskeer API key voor weergave
 */
function maskApiKey(key) {
  if (!key || key.length < 12) return '••••••••';
  return key.substring(0, 8) + '••••••••' + key.substring(key.length - 4);
}

/**
 * Toon status bericht
 */
function showStatus(message, type) {
  const status = document.getElementById('status');
  status.textContent = message;
  status.className = 'status ' + type;
}
