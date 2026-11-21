(function () {
  const DATA = window.APP_DATA || {};

  // ---------------------------------------------------------------
  // Tabs
  // ---------------------------------------------------------------
  const tabBtns = document.querySelectorAll(".tab-btn");
  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      tabBtns.forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById("panel-" + btn.dataset.tab).classList.add("active");
    });
  });

  // ---------------------------------------------------------------
  // Sound classification
  // ---------------------------------------------------------------
  const fileInput = document.getElementById("audio-file-input");
  const dropzone = document.getElementById("dropzone");
  const dzFilename = document.getElementById("dz-filename");
  const liveBtn = document.getElementById("live-record-btn");
  const soundStatus = document.getElementById("sound-status");
  const soundResult = document.getElementById("sound-result");
  const iconStage = document.getElementById("icon-stage");
  const iconClass = document.getElementById("icon-class");

  function setSoundStatus(text, kind) {
    soundStatus.textContent = text || "";
    soundStatus.className = "status-line" + (kind ? " " + kind : "");
  }

  function renderProbBars(probs) {
    return probs.map((p) => `
      <div class="prob-row">
        <div class="prob-row-top">
          <span class="pname">${escapeHtml(p.label)}</span>
          <span class="pval">${(p.value * 100).toFixed(1)}%</span>
        </div>
        <div class="prob-track"><div class="prob-fill" style="width:${Math.max(2, p.value * 100)}%"></div></div>
      </div>
    `).join("");
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[c]));
  }

  function renderResult(data) {
    soundResult.innerHTML = `
      <div class="result-headline">
        <span class="label">${escapeHtml(data.label)}</span>
        <span class="conf">${(data.confidence * 100).toFixed(1)}% confidence</span>
      </div>
      <div class="result-source">Source: ${escapeHtml(data.source)}</div>
      ${renderProbBars(data.probs)}
    `;

    if (data.gif_url) {
      iconStage.innerHTML = `<img src="${data.gif_url}" alt="${escapeHtml(data.label)}">`;
    } else {
      iconStage.innerHTML = `<span class="placeholder">🔈</span>`;
    }
    iconClass.textContent = data.label;
  }

  async function sendPrediction(url, formData, busyMessage) {
    setSoundStatus(busyMessage);
    try {
      const res = await fetch(url, { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        setSoundStatus(data.error || "Something went wrong.", "err");
        return;
      }
      renderResult(data);
      setSoundStatus("Done.", "ok");
    } catch (err) {
      setSoundStatus("Network error: " + err.message, "err");
    }
  }

  function classifyPickedFile(file) {
    if (!file) return;
    if (dzFilename) dzFilename.textContent = file.name;
    const fd = new FormData();
    fd.append("audio", file, file.name);
    sendPrediction(DATA.endpoints.predictFile, fd, "Processing " + file.name + "…");
  }

  if (fileInput) {
    fileInput.addEventListener("change", () => {
      classifyPickedFile(fileInput.files[0]);
      fileInput.value = "";
    });
  }

  if (dropzone) {
    // Only act on drags/drops over empty space in the zone - the
    // "Choose file from device" label already opens the picker itself,
    // so we don't want a second click handler fighting it.
    ["dragenter", "dragover"].forEach((evt) =>
      dropzone.addEventListener(evt, (e) => { e.preventDefault(); dropzone.classList.add("drag"); })
    );
    ["dragleave", "drop"].forEach((evt) =>
      dropzone.addEventListener(evt, (e) => { e.preventDefault(); dropzone.classList.remove("drag"); })
    );
    dropzone.addEventListener("drop", (e) => {
      classifyPickedFile(e.dataTransfer.files[0]);
    });
  }

  if (liveBtn) {
    liveBtn.addEventListener("click", async () => {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        setSoundStatus("This browser doesn't support microphone recording.", "err");
        return;
      }
      liveBtn.disabled = true;
      liveBtn.classList.add("is-recording");
      liveBtn.textContent = "Recording… 5s";
      setSoundStatus("Recording 5 seconds — make the sound now!");

      try {
        const recorder = new WavRecorder();
        const blob = await recorder.record(5);
        liveBtn.textContent = "Record live (5s)";
        liveBtn.classList.remove("is-recording");
        liveBtn.disabled = false;

        const fd = new FormData();
        fd.append("audio", blob, "live.wav");
        await sendPrediction(DATA.endpoints.predictLive, fd, "Analysing recording…");
      } catch (err) {
        liveBtn.textContent = "Record live (5s)";
        liveBtn.classList.remove("is-recording");
        liveBtn.disabled = false;
        setSoundStatus("Microphone error: " + err.message, "err");
      }
    });
  }

  // ---------------------------------------------------------------
  // Text to speech
  // ---------------------------------------------------------------
  const ttsLang = document.getElementById("tts-lang");
  const ttsText = document.getElementById("tts-text");
  const ttsSpeakBtn = document.getElementById("tts-speak-btn");
  const ttsDownloadBtn = document.getElementById("tts-download-btn");
  const ttsAudio = document.getElementById("tts-audio");
  const ttsStatus = document.getElementById("tts-status");

  function setTtsStatus(text, kind) {
    ttsStatus.textContent = text || "";
    ttsStatus.className = "status-line" + (kind ? " " + kind : "");
  }

  if (ttsSpeakBtn) {
    ttsSpeakBtn.addEventListener("click", async () => {
      const text = ttsText.value.trim();
      if (!text) {
        setTtsStatus("Please enter some text first.", "err");
        return;
      }
      ttsSpeakBtn.disabled = true;
      setTtsStatus("Generating audio in " + ttsLang.value + "…");
      try {
        const res = await fetch(DATA.endpoints.tts, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text, language: ttsLang.value })
        });
        const data = await res.json();
        if (!res.ok || !data.ok) {
          setTtsStatus(data.error || "Something went wrong.", "err");
          return;
        }
        ttsAudio.src = data.audio_url;
        ttsAudio.style.display = "block";
        ttsAudio.play().catch(() => {});
        ttsDownloadBtn.style.display = "inline-flex";
        ttsDownloadBtn.onclick = () => {
          const a = document.createElement("a");
          a.href = data.audio_url;
          a.download = "speech.mp3";
          a.click();
        };
        setTtsStatus(data.message, "ok");
      } catch (err) {
        setTtsStatus("Network error: " + err.message, "err");
      } finally {
        ttsSpeakBtn.disabled = false;
      }
    });
  }

  // ---------------------------------------------------------------
  // Speech to text (browser Web Speech API — recognition happens
  // client-side, result is logged to history via a small API call)
  // ---------------------------------------------------------------
  const sttLang = document.getElementById("stt-lang");
  const sttBtn = document.getElementById("stt-listen-btn");
  const sttClearBtn = document.getElementById("stt-clear-btn");
  const sttTranscript = document.getElementById("stt-transcript");
  const sttStatus = document.getElementById("stt-status");

  function setSttStatus(html, kind) {
    sttStatus.innerHTML = html || "";
    sttStatus.className = "status-line" + (kind ? " " + kind : "");
  }

  const SpeechRecognitionCls = window.SpeechRecognition || window.webkitSpeechRecognition;

  if (sttBtn) {
    if (!SpeechRecognitionCls) {
      sttBtn.disabled = true;
      setSttStatus("Speech recognition isn't supported in this browser — try Chrome.", "err");
    } else {
      sttBtn.addEventListener("click", () => {
        const recognition = new SpeechRecognitionCls();
        recognition.lang = DATA.sttLangCodes[sttLang.value] || "en-IN";
        recognition.interimResults = true;
        recognition.maxAlternatives = 1;

        let finalText = "";
        sttBtn.disabled = true;
        setSttStatus('<span class="mic-dot"></span>Listening in ' + sttLang.value + '…');

        recognition.onresult = (event) => {
          let interim = "";
          for (let i = event.resultIndex; i < event.results.length; i++) {
            const transcript = event.results[i][0].transcript;
            if (event.results[i].isFinal) finalText += transcript + " ";
            else interim += transcript;
          }
          sttTranscript.textContent = (finalText + interim).trim();
        };

        recognition.onerror = (event) => {
          setSttStatus("Error: " + event.error, "err");
        };

        recognition.onend = async () => {
          sttBtn.disabled = false;
          const text = finalText.trim();
          if (text) {
            setSttStatus("Recognized successfully.", "ok");
            try {
              await fetch(DATA.endpoints.sttLog, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ transcript: text, language: sttLang.value })
              });
            } catch (err) { /* logging is best-effort */ }
          } else {
            setSttStatus("No speech detected.", "err");
          }
        };

        recognition.start();
      });
    }
  }

  if (sttClearBtn) {
    sttClearBtn.addEventListener("click", () => {
      sttTranscript.textContent = "";
      setSttStatus("");
    });
  }
})();
