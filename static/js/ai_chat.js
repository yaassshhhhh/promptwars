/**
 * GenAI Conversational Assistant Engine for Urban Air Quality Assistant
 * Handles AI chat, prompt injection, voice synthesis/recognition,
 * and contextual environment syncing.
 */

window.AIChat = {
  chatMessages: [],
  speechSynth: window.speechSynthesis,
  recognition: null,
  isRecording: false,

  init() {
    this.initSpeech();
    this.bindEvents();
    this.updateContext();
  },

  initSpeech() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      console.warn("Speech recognition not supported in this browser environment.");
      const voiceBtn = document.getElementById('voiceInputBtn');
      if (voiceBtn) voiceBtn.classList.add('hidden');
      const voiceBadge = document.getElementById('voiceEnabledBadgeText');
      if (voiceBadge) voiceBadge.classList.add('hidden');
      const phoneVoiceBtn = document.getElementById('phoneVoiceQueryBtn');
      if (phoneVoiceBtn) phoneVoiceBtn.classList.add('hidden');
      return;
    }

    try {
      this.recognition = new SpeechRecognition();
      this.recognition.continuous = false;
      this.recognition.interimResults = true;
      this.recognition.lang = 'en-US';

      this.recognition.onstart = () => {
        this.isRecording = true;
        const statusEl = document.getElementById('voiceStatus');
        const statusText = document.getElementById('voiceStatusText');
        const btn = document.getElementById('voiceInputBtn');
        const input = document.getElementById('chatInput');
        if (statusEl) statusEl.classList.remove('hidden');
        if (statusText) statusText.textContent = "🎙️ Listening... speak your query now";
        if (btn) {
          btn.classList.add('bg-rose-600', 'text-white', 'animate-pulse');
          btn.classList.remove('bg-[#122c1f]', 'text-rose-300');
        }
        if (input) input.placeholder = "🎙️ Listening... speak your query now";
      };

      this.recognition.onresult = (event) => {
        let transcript = '';
        for (let i = event.resultIndex; i < event.results.length; i++) {
          transcript += event.results[i][0].transcript;
        }
        const input = document.getElementById('chatInput');
        if (input && transcript) {
          input.value = transcript;
          input.focus();
        }
      };

      this.recognition.onend = () => {
        this.isRecording = false;
        const statusEl = document.getElementById('voiceStatus');
        const btn = document.getElementById('voiceInputBtn');
        const input = document.getElementById('chatInput');
        if (btn) {
          btn.classList.remove('bg-rose-600', 'text-white', 'animate-pulse');
          btn.classList.add('bg-[#122c1f]', 'text-rose-300');
        }
        if (input && !input.value) {
          input.placeholder = "Ask Kaze about routines, DIY purifiers, school runs, or smog impact...";
        }
        setTimeout(() => {
          if (statusEl && !this.isRecording) statusEl.classList.add('hidden');
        }, 1200);
      };

      this.recognition.onerror = (err) => {
        console.warn("SpeechRecognition notice:", err);
        this.isRecording = false;
        const statusEl = document.getElementById('voiceStatus');
        const statusText = document.getElementById('voiceStatusText');
        const btn = document.getElementById('voiceInputBtn');
        const input = document.getElementById('chatInput');
        if (btn) {
          btn.classList.remove('bg-rose-600', 'text-white', 'animate-pulse');
          btn.classList.add('bg-[#122c1f]', 'text-rose-300');
        }
        if (input) input.placeholder = "Ask Kaze about routines, DIY purifiers, school runs, or smog impact...";
        if (statusEl && statusText) {
          statusEl.classList.remove('hidden');
          if (err.error === 'not-allowed') {
            statusText.textContent = "⚠️ Microphone permission denied in browser. Please allow microphone access in site settings.";
          } else if (err.error === 'no-speech') {
            statusText.textContent = "No speech detected. Tap mic to retry.";
          } else {
            statusText.textContent = `Mic notice (${err.error}). Tap mic to speak.`;
          }
          setTimeout(() => statusEl.classList.add('hidden'), 4000);
        }
      };
    } catch (e) {
      console.warn("SpeechRecognition initialization failed:", e);
      const voiceBtn = document.getElementById('voiceInputBtn');
      if (voiceBtn) voiceBtn.classList.add('hidden');
      const voiceBadge = document.getElementById('voiceEnabledBadgeText');
      if (voiceBadge) voiceBadge.classList.add('hidden');
      const phoneVoiceBtn = document.getElementById('phoneVoiceQueryBtn');
      if (phoneVoiceBtn) phoneVoiceBtn.classList.add('hidden');
    }
  },

  toggleSpeech() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      const voiceBtn = document.getElementById('voiceInputBtn');
      if (voiceBtn) voiceBtn.classList.add('hidden');
      const voiceBadge = document.getElementById('voiceEnabledBadgeText');
      if (voiceBadge) voiceBadge.classList.add('hidden');
      const phoneVoiceBtn = document.getElementById('phoneVoiceQueryBtn');
      if (phoneVoiceBtn) phoneVoiceBtn.classList.add('hidden');
      alert("Web Speech recognition is not supported in this browser environment. Please type your query in the chat input.");
      return;
    }
    if (!this.recognition) {
      this.initSpeech();
    }
    if (this.isRecording) {
      try { this.recognition.stop(); } catch (e) {}
    } else {
      try {
        this.recognition.start();
      } catch (e) {
        console.warn("Recognition start warning:", e);
        const statusEl = document.getElementById('voiceStatus');
        const statusText = document.getElementById('voiceStatusText');
        if (statusEl && statusText) {
          statusEl.classList.remove('hidden');
          statusText.textContent = "⚠️ Could not start microphone: " + (e.message || "already active");
          setTimeout(() => statusEl.classList.add('hidden'), 3500);
        }
      }
    }
  },

  updateContext() {
    const city = window.CurrentCityData ? window.CurrentCityData.name : "Delhi NCR";
    const aqi = window.CurrentCityData ? window.CurrentCityData.aqi : 348;
    
    const activeProfiles = [];
    if (document.getElementById('profileInfants')?.checked) activeProfiles.push("👶 Infants");
    if (document.getElementById('profileElderly')?.checked) activeProfiles.push("👵 Seniors (65+)");
    if (document.getElementById('profileAsthma')?.checked) activeProfiles.push("🫁 Asthma");
    if (document.getElementById('profilePets')?.checked) activeProfiles.push("🐾 Pets");

    // Update Context Pill in chat header
    const pill = document.getElementById('chatContextPill');
    if (pill) {
      const profStr = activeProfiles.length > 0 ? activeProfiles.join(" &bull; ") : "General Population";
      pill.innerHTML = `📍 <strong>${city}</strong> (AQI ${aqi}) &bull; ${profStr}`;
    }

    // Update active engine status indicator
    const engineBadge = document.getElementById('kazeEngineBadge');
    if (engineBadge) {
      const hasKey = !!localStorage.getItem('aura_gemini_key') || !!window.BACKEND_GEMINI_ACTIVE;
      if (hasKey) {
        engineBadge.textContent = "Gemini 2.5 Flash Cloud Active";
        engineBadge.className = "text-[9px] sm:text-[10px] px-2 py-0.5 rounded font-medium bg-emerald-950 text-emerald-300 border border-emerald-700 shrink-0";
      } else {
        engineBadge.textContent = "Expert Rule Engine Active";
        engineBadge.className = "text-[9px] sm:text-[10px] px-2 py-0.5 rounded font-medium bg-amber-950 text-amber-300 border border-amber-800/80 shrink-0";
      }
    }

    // If chat has only the welcome greeting (or empty), refresh greeting with new city & profile
    if (this.chatMessages.length <= 1) {
      this.sendInitialGreeting();
    }
  },

  bindEvents() {
    // Form submit
    const form = document.getElementById('chatForm');
    if (form) {
      form.addEventListener('submit', (e) => {
        e.preventDefault();
        const input = document.getElementById('chatInput');
        const msg = input.value.trim();
        if (msg) {
          input.value = '';
          this.sendMessage(msg);
        }
      });
    }

    // Voice button
    const voiceBtn = document.getElementById('voiceInputBtn');
    if (voiceBtn) {
      voiceBtn.addEventListener('click', () => this.toggleSpeech());
    }

    // Quick prompts
    document.querySelectorAll('.quick-prompt-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        const text = e.currentTarget.textContent.trim().replace(/^[^a-zA-Z0-9]+/, '');
        this.sendMessage(text);
      });
    });

    // Clear chat
    const clearBtn = document.getElementById('clearChatBtn');
    if (clearBtn) {
      clearBtn.addEventListener('click', () => {
        this.chatMessages = [];
        const container = document.getElementById('chatMessages');
        if (container) container.innerHTML = '';
        this.sendInitialGreeting();
      });
    }
  },

  sendInitialGreeting() {
    const city = window.CurrentCityData ? window.CurrentCityData.name : "Delhi NCR";
    const aqi = window.CurrentCityData ? window.CurrentCityData.aqi : 348;
    const cat = window.CurrentCityData ? window.CurrentCityData.category : "Hazardous";
    const ventWindow = window.CurrentCityData ? window.CurrentCityData.safe_ventilation_window : "1:30 PM - 3:30 PM";

    const hasInfants = document.getElementById('profileInfants')?.checked;
    const hasElderly = document.getElementById('profileElderly')?.checked;
    const hasAsthma = document.getElementById('profileAsthma')?.checked;
    const hasPets = document.getElementById('profilePets')?.checked;

    let vulnAlerts = [];
    if (hasInfants) vulnAlerts.push("• 👶 **Infants/Children Protected**: Pediatric airway alerts active; avoid outdoor stroller strolls during morning inversions.");
    if (hasElderly) vulnAlerts.push("• 👵 **Seniors (65+) Guard**: Reschedule 6:00–10:30 AM morning walks to the safe solar window (**" + ventWindow + "**).");
    if (hasAsthma) vulnAlerts.push("• 🫁 **Asthma / Respiratory**: Keep bronchodilator inhalers accessible; indoor continuous HEPA filtration prioritized.");
    if (hasPets) vulnAlerts.push("• 🐾 **Pet Safeguards**: Wipe paws after brief outdoor breaks; avoid aerosol cleansers.");

    const vulnSection = vulnAlerts.length > 0 
      ? "\n\n**Active Household Vulnerability Safeguards:**\n" + vulnAlerts.join("\n")
      : "";

    const greeting = `### 🛡️ Kaze • Urban Air Quality AI Advisor
Welcome! I am **Kaze**, your autonomous environmental advisor for navigating winter smog, thermal inversions, and hazardous urban air in **${city}** (Current AQI: **${aqi}** • **${cat}**).${vulnSection}

**Core Action Capabilities for ${city}:**
1. 🌬️ **Adaptive Inversion Scheduling**: Identify peak ground-inversion hazard hours vs the safe solar ventilation window (**${ventWindow}**).
2. 🌀 **Hospital-Grade DIY Hacks**: Step-by-step guidance for the $45 Corsi-Rosenthal box, weatherstripping, and zero-combustion kitchen defense.
3. 💚 **Quantified Climate & Lung Savings**: Calculate exact community CO2 spared (~118 smartphone charges/kg) and equivalent cigarettes shielded from lungs.

*Ask a specific question (e.g., "Is it safe for my asthmatic mother to walk at 8am?"), or request a custom daily routine!*`;

    const container = document.getElementById('chatMessages');
    if (container) container.innerHTML = '';
    this.chatMessages = [{ sender: 'assistant', text: greeting }];
    this.renderMessage('assistant', greeting);
  },

  async sendMessage(promptText) {
    if (!promptText) return;

    // Render User Message
    this.renderMessage('user', promptText);

    // Show Typing Indicator
    const typingId = this.showTypingIndicator();

    // Gather contextual parameters
    const cityData = window.CurrentCityData || { name: 'Delhi NCR', aqi: 348, category: 'Hazardous' };
    const purifierHours = parseInt(document.getElementById('purifierHoursInput')?.value || 10);
    const context = {
      city: cityData.name,
      aqi: cityData.aqi,
      category: cityData.category,
      purifier_hours: purifierHours,
      profile: {
        infants: document.getElementById('profileInfants')?.checked || false,
        elderly: document.getElementById('profileElderly')?.checked || false,
        asthma: document.getElementById('profileAsthma')?.checked || false,
        pets: document.getElementById('profilePets')?.checked || false
      },
      commute: {
        mode: window.ImpactCalculator ? window.ImpactCalculator.getSelectedTransitMode() : 'metro',
        distance_km: parseFloat(document.getElementById('commuteKmInput')?.value || 14),
        purifier_hours: purifierHours
      }
    };

    const apiKey = localStorage.getItem('aura_gemini_key') || null;

    try {
      const resp = await fetch('/api/kaze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: promptText,
          context: context,
          api_key: apiKey
        })
      });

      this.removeTypingIndicator(typingId);

      if (resp.ok) {
        const data = await resp.json();
        
        // Update provider badge
        const badge = document.getElementById('kazeEngineBadge');
        if (badge && data.provider) {
          badge.textContent = data.provider;
          if (data.provider.toLowerCase().includes("gemini")) {
            badge.className = "text-[9px] sm:text-[10px] px-2 py-0.5 rounded font-medium bg-emerald-950 text-emerald-300 border border-emerald-700 shrink-0";
          } else {
            badge.className = "text-[9px] sm:text-[10px] px-2 py-0.5 rounded font-medium bg-amber-950 text-amber-300 border border-amber-800/80 shrink-0";
          }
        }

        // Render AI Message without appending unrelated calculator chips
        this.renderMessage('assistant', data.reply);

        // Update Impact Calculator if updated
        if (data.impact && window.ImpactCalculator) {
          window.ImpactCalculator.currentMetrics = data.impact;
          window.ImpactCalculator.updateUI(data.impact);
        }
      } else {
        this.renderMessage('assistant', "⚠️ I encountered an error connecting to the reasoning service. Please check your network or try again in a moment.");
      }
    } catch (err) {
      this.removeTypingIndicator(typingId);
      console.error("Chat error:", err);
      this.renderMessage('assistant', "⚠️ Offline notice: I am running in local mode. Please verify the backend server is active.");
    }
  },

  renderMessage(sender, text, impact = null) {
    const container = document.getElementById('chatMessages');
    if (!container) return;

    const msgDiv = document.createElement('div');
    msgDiv.className = `flex gap-3 ${sender === 'user' ? 'justify-end' : 'justify-start'}`;

    if (sender === 'user') {
      msgDiv.innerHTML = `
        <div class="max-w-[85%] bg-emerald-700/80 text-white rounded-2xl rounded-tr-sm px-4 py-2.5 shadow-md text-sm border border-emerald-600/50 break-words overflow-hidden">
          <p>${this.escapeHtml(text)}</p>
        </div>
      `;
    } else {
      // Parse markdown
      const parsedHtml = window.marked ? marked.parse(text) : `<p>${text}</p>`;

      let impactBadge = '';
      if (impact) {
        impactBadge = `
          <div class="mt-3 pt-2.5 border-t border-emerald-900/60 flex flex-wrap items-center gap-2 text-xs">
            <span class="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800">
              🌱 -${impact.co2_saved_kg} kg CO₂
            </span>
            <span class="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-950 text-teal-300 border border-emerald-800">
              💨 -${impact.pm25_avoided_g}g PM2.5
            </span>
            <span class="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-950 text-amber-300 border border-emerald-800">
              🫁 -${impact.cigarettes_avoided} Cigs Eq.
            </span>
          </div>
        `;
      }

      msgDiv.innerHTML = `
        <div class="w-8 h-8 rounded-xl bg-gradient-to-tr from-rose-600 via-rose-500 to-amber-400 flex items-center justify-center text-white font-bold text-xs shrink-0 shadow-sm mt-0.5 border border-rose-300/40 font-kanji">
          風
        </div>
        <div class="max-w-[88%] bg-[#0e221b] text-slate-200 rounded-2xl rounded-tl-sm px-4 py-3 shadow-md border border-emerald-800/40 prose-dark text-sm break-words overflow-hidden">
          ${parsedHtml}
          ${impactBadge}
        </div>
      `;
    }

    container.appendChild(msgDiv);
    container.scrollTop = container.scrollHeight;
  },

  showTypingIndicator() {
    const container = document.getElementById('chatMessages');
    const id = 'typing-' + Date.now();
    const typingDiv = document.createElement('div');
    typingDiv.id = id;
    typingDiv.className = 'flex gap-3 justify-start';
    typingDiv.innerHTML = `
      <div class="w-8 h-8 rounded-xl bg-gradient-to-tr from-rose-600 via-rose-500 to-amber-400 flex items-center justify-center text-white font-bold text-xs shrink-0 shadow-sm mt-0.5 border border-rose-300/40 font-kanji">
        風
      </div>
      <div class="bg-[#10241c] rounded-2xl rounded-tl-sm px-4 py-3 border border-emerald-800/40 flex items-center gap-1.5">
        <span class="w-2 h-2 rounded-full bg-emerald-400 animate-bounce"></span>
        <span class="w-2 h-2 rounded-full bg-emerald-400 animate-bounce [animation-delay:0.2s]"></span>
        <span class="w-2 h-2 rounded-full bg-emerald-400 animate-bounce [animation-delay:0.4s]"></span>
      </div>
    `;
    container.appendChild(typingDiv);
    container.scrollTop = container.scrollHeight;
    return id;
  },

  removeTypingIndicator(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
  },

  escapeHtml(str) {
    return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
};
