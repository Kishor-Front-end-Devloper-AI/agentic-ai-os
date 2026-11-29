"""Embedded Web Speech API (STT + Wake Word + TTS) component for AOS."""

from __future__ import annotations

import html
import json
import streamlit.components.v1 as components


def render_voice_component(
    wake_word: str = "Hey rama",
    listening_enabled: bool = False,
    tts_message: str = "",
    tts_nonce: int = 0,
) -> None:
    """Render the continuous wake-word listener and TTS feedback widget."""
    safe_wake_word = json.dumps(wake_word.strip() or "Hey rama")
    safe_tts = json.dumps(tts_message.strip())
    enabled_js = "true" if listening_enabled else "false"
    wake_display = html.escape(wake_word.strip() or "Hey rama")

    component_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <style>
        * {{ box-sizing: border-box; font-family: 'Inter', 'Segoe UI', system-ui, sans-serif; }}
        body {{
          margin: 0;
          padding: 0;
          background: transparent;
          color: #e2e8f0;
        }}
        #aos-voice-hud {{
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          padding: 8px 12px;
          border-radius: 10px;
          background: linear-gradient(135deg, rgba(15, 23, 42, 0.95), rgba(30, 41, 59, 0.85));
          border: 1px solid rgba(56, 189, 248, 0.28);
          font-size: 12.5px;
        }}
        .hud-left {{
          display: flex;
          align-items: center;
          gap: 8px;
          min-width: 0;
        }}
        .pulse-dot {{
          width: 9px;
          height: 9px;
          border-radius: 50%;
          background: #64748b;
          flex-shrink: 0;
        }}
        .pulse-dot.active {{
          background: #10b981;
          box-shadow: 0 0 8px #10b981;
          animation: pulse 1.5s infinite;
        }}
        .pulse-dot.capturing {{
          background: #38bdf8;
          box-shadow: 0 0 10px #38bdf8;
        }}
        @keyframes pulse {{
          0% {{ transform: scale(1); opacity: 1; }}
          50% {{ transform: scale(1.35); opacity: 0.65; }}
          100% {{ transform: scale(1); opacity: 1; }}
        }}
        .wake-pill {{
          background: rgba(56, 189, 248, 0.14);
          color: #7dd3fc;
          border: 1px solid rgba(56, 189, 248, 0.3);
          padding: 2px 8px;
          border-radius: 999px;
          font-family: monospace;
          font-size: 11px;
          white-space: nowrap;
        }}
        #voice-status {{
          color: #94a3b8;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }}
        .hud-actions {{
          display: flex;
          gap: 6px;
          flex-shrink: 0;
        }}
        button.hud-btn {{
          background: rgba(30, 41, 59, 0.9);
          color: #e2e8f0;
          border: 1px solid rgba(148, 163, 184, 0.3);
          border-radius: 7px;
          padding: 4px 10px;
          font-size: 11.5px;
          cursor: pointer;
          transition: all 0.15s ease;
        }}
        button.hud-btn:hover {{
          border-color: #38bdf8;
          color: #7dd3fc;
        }}
      </style>
    </head>
    <body>
      <div id="aos-voice-hud" data-wake-word="{wake_display}">
        <div class="hud-left">
          <span id="voice-dot" class="pulse-dot"></span>
          <span class="wake-pill">Wake: "{wake_display}"</span>
          <span id="voice-status">Voice idle</span>
        </div>
        <div class="hud-actions">
          <button id="ptt-btn" class="hud-btn" type="button">Mic Push-to-Talk</button>
        </div>
      </div>

      <script>
        (function() {{
          const wakeWord = {safe_wake_word}.toLowerCase().trim();
          const listeningEnabled = {enabled_js};
          const ttsMessage = {safe_tts};
          const ttsNonce = {int(tts_nonce)};

          const dot = document.getElementById("voice-dot");
          const statusEl = document.getElementById("voice-status");
          const pttBtn = document.getElementById("ptt-btn");

          function setStatus(text, mode) {{
            statusEl.textContent = text;
            dot.className = "pulse-dot" + (mode ? " " + mode : "");
          }}

          function speakStatus(text) {{
            if (!text || !("speechSynthesis" in window)) return;
            const key = "aos_tts_nonce";
            try {{
              if (window.sessionStorage.getItem(key) === String(ttsNonce)) return;
              window.sessionStorage.setItem(key, String(ttsNonce));
            }} catch (e) {{}}
            try {{
              window.speechSynthesis.cancel();
              const utter = new SpeechSynthesisUtterance(text);
              utter.rate = 1.03;
              utter.pitch = 1.0;
              window.speechSynthesis.speak(utter);
            }} catch (e) {{}}
          }}

          function dispatchToCommandDock(commandText) {{
            if (!commandText) return;
            try {{
              const doc = window.parent.document;
              const input = doc.querySelector('input[aria-label="AOS Command Prompt"], textarea[aria-label="AOS Command Prompt"]');
              if (input) {{
                const proto = input.tagName === "TEXTAREA"
                  ? window.parent.HTMLTextAreaElement.prototype
                  : window.parent.HTMLInputElement.prototype;
                const setter = Object.getOwnPropertyDescriptor(proto, "value").set;
                setter.call(input, commandText);
                input.dispatchEvent(new Event("input", {{ bubbles: true }}));
                input.dispatchEvent(new Event("change", {{ bubbles: true }}));
                setTimeout(() => {{
                  const buttons = Array.from(doc.querySelectorAll("button"));
                  const runBtn = buttons.find((b) => b.innerText.includes("Execute"));
                  if (runBtn) runBtn.click();
                }}, 180);
              }}
            }} catch (err) {{
              setStatus("Captured: " + commandText, "capturing");
            }}
          }}

          if (ttsMessage) {{
            speakStatus(ttsMessage);
          }}

          const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
          if (!SpeechRecognition) {{
            setStatus("Web Speech API unavailable in this browser", "");
            pttBtn.disabled = true;
            return;
          }}

          let recognition = null;
          let captureNext = false;

          function startRecognition(singleShot) {{
            if (recognition) {{
              try {{ recognition.stop(); }} catch (e) {{}}
            }}
            recognition = new SpeechRecognition();
            recognition.continuous = !singleShot;
            recognition.interimResults = false;
            recognition.lang = "en-US";

            recognition.onstart = () => {{
              if (singleShot || captureNext) {{
                setStatus("Listening for command...", "capturing");
              }} else {{
                setStatus('Passive wake listener active ("' + wakeWord + '")', "active");
              }}
            }};

            recognition.onresult = (event) => {{
              const last = event.results[event.results.length - 1];
              if (!last || !last[0]) return;
              const transcript = last[0].transcript.trim();
              const lower = transcript.toLowerCase();

              if (singleShot || captureNext) {{
                captureNext = false;
                setStatus("Command captured: " + transcript, "capturing");
                dispatchToCommandDock(transcript);
                return;
              }}

              const idx = lower.indexOf(wakeWord);
              if (idx !== -1) {{
                const remainder = transcript.slice(idx + wakeWord.length).replace(/^[,:\\s]+/, "").trim();
                if (remainder.length > 1) {{
                  setStatus("Wake word matched -> " + remainder, "capturing");
                  dispatchToCommandDock(remainder);
                }} else {{
                  captureNext = true;
                  setStatus("Wake word heard! Speak your command...", "capturing");
                }}
              }}
            }};

            recognition.onerror = (e) => {{
              setStatus("Mic notice: " + (e.error || "blocked"), "");
            }};

            recognition.onend = () => {{
              if (listeningEnabled && !singleShot) {{
                setTimeout(() => startRecognition(false), 350);
              }} else if (!listeningEnabled) {{
                setStatus("Voice idle", "");
              }}
            }};

            try {{
              recognition.start();
            }} catch (e) {{
              setStatus("Click Mic to grant permission", "");
            }}
          }}

          pttBtn.addEventListener("click", () => {{
            captureNext = true;
            startRecognition(true);
          }});

          if (listeningEnabled) {{
            startRecognition(false);
          }} else {{
            setStatus("Voice ready (toggle ON for passive wake word)", "");
          }}
        }})();
      </script>
    </body>
    </html>
    """
    components.html(component_html, height=58)
