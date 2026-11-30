"""Embedded Web Speech API (Voice Wake Word + Speak + Spoken Feedback) widget."""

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
    """Render a friendly, light-themed voice assistant bar."""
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
          color: #0f172a;
        }}
        #aos-voice-hud {{
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          padding: 10px 14px;
          border-radius: 12px;
          background: linear-gradient(135deg, #ffffff 0%, #eef2ff 100%);
          border: 1px solid #c7d2fe;
          box-shadow: 0 3px 10px rgba(79, 70, 229, 0.08);
          font-size: 13px;
        }}
        .hud-left {{
          display: flex;
          align-items: center;
          gap: 9px;
          min-width: 0;
        }}
        .pulse-dot {{
          width: 9px;
          height: 9px;
          border-radius: 50%;
          background: #94a3b8;
          flex-shrink: 0;
        }}
        .pulse-dot.active {{
          background: #10b981;
          box-shadow: 0 0 8px rgba(16, 185, 129, 0.7);
          animation: pulse 1.5s infinite;
        }}
        .pulse-dot.capturing {{
          background: #4f46e5;
          box-shadow: 0 0 10px rgba(79, 70, 229, 0.65);
        }}
        @keyframes pulse {{
          0% {{ transform: scale(1); opacity: 1; }}
          50% {{ transform: scale(1.35); opacity: 0.65; }}
          100% {{ transform: scale(1); opacity: 1; }}
        }}
        .wake-pill {{
          background: #e0e7ff;
          color: #3730a3;
          border: 1px solid #c7d2fe;
          padding: 3px 9px;
          border-radius: 999px;
          font-weight: 600;
          font-size: 11.5px;
          white-space: nowrap;
        }}
        #voice-status {{
          color: #475569;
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
          background: #4f46e5;
          color: #ffffff;
          border: 1px solid #4338ca;
          border-radius: 8px;
          padding: 6px 12px;
          font-size: 12px;
          font-weight: 600;
          cursor: pointer;
          transition: background 0.15s ease;
        }}
        button.hud-btn:hover {{
          background: #4338ca;
        }}
        button.hud-btn:disabled {{
          background: #cbd5e1;
          border-color: #cbd5e1;
          color: #64748b;
          cursor: not-allowed;
        }}
      </style>
    </head>
    <body>
      <div id="aos-voice-hud" data-wake-word="{wake_display}">
        <div class="hud-left">
          <span id="voice-dot" class="pulse-dot"></span>
          <span class="wake-pill">Say "{wake_display}"</span>
          <span id="voice-status">Click Speak or turn on hands-free listening in Settings</span>
        </div>
        <div class="hud-actions">
          <button id="ptt-btn" class="hud-btn" type="button">🎙️ Speak Task</button>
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
                  const runBtn = buttons.find((b) => b.innerText.includes("Run Task") || b.innerText.includes("Execute"));
                  if (runBtn) runBtn.click();
                }}, 180);
              }}
            }} catch (err) {{
              setStatus("Heard: " + commandText, "capturing");
            }}
          }}

          if (ttsMessage) {{
            speakStatus(ttsMessage);
          }}

          const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
          if (!SpeechRecognition) {{
            setStatus("Voice input works in Chrome or Edge browsers", "");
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
                setStatus("Listening... speak your request now", "capturing");
              }} else {{
                setStatus('Listening for "' + wakeWord + '"...', "active");
              }}
            }};

            recognition.onresult = (event) => {{
              const last = event.results[event.results.length - 1];
              if (!last || !last[0]) return;
              const transcript = last[0].transcript.trim();
              const lower = transcript.toLowerCase();

              if (singleShot || captureNext) {{
                captureNext = false;
                setStatus("Running: " + transcript, "capturing");
                dispatchToCommandDock(transcript);
                return;
              }}

              const idx = lower.indexOf(wakeWord);
              if (idx !== -1) {{
                const remainder = transcript.slice(idx + wakeWord.length).replace(/^[,:\\s]+/, "").trim();
                if (remainder.length > 1) {{
                  setStatus("Heard command: " + remainder, "capturing");
                  dispatchToCommandDock(remainder);
                }} else {{
                  captureNext = true;
                  setStatus("Yes! Speak your task now...", "capturing");
                }}
              }}
            }};

            recognition.onerror = (e) => {{
              setStatus("Microphone notice: " + (e.error || "please allow mic access"), "");
            }};

            recognition.onend = () => {{
              if (listeningEnabled && !singleShot) {{
                setTimeout(() => startRecognition(false), 350);
              }} else if (!listeningEnabled) {{
                setStatus('Click "Speak Task" anytime to talk', "");
              }}
            }};

            try {{
              recognition.start();
            }} catch (e) {{
              setStatus("Click Speak Task to allow microphone", "");
            }}
          }}

          pttBtn.addEventListener("click", () => {{
            captureNext = true;
            startRecognition(true);
          }});

          if (listeningEnabled) {{
            startRecognition(false);
          }} else {{
            setStatus('Click "Speak Task" or turn on hands-free listening in Settings', "");
          }}
        }})();
      </script>
    </body>
    </html>
    """
    components.html(component_html, height=62)
