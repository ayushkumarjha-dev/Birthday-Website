from playwright.sync_api import sync_playwright

JS_CODE = """
var musicEl = null, musicOk = false, musicDead = false, musicOn = true, musicStarted = false, musicWanted = true, melody = null;

var MUSIC_MGR = (function () {
  var STORAGE_KEY = "chakor-music";
  var FINALE_STORAGE_KEY = "chakor-finale-song";

  var TRACKS = {
    welcome: {
      key: "welcome",
      title: "Ve Haaniyaan",
      sub: "Acoustic Cover",
      paths: ["audio/ve-haaniyaan-instrumental.mp3", "assets/audio/ve-haaniyaan-instrumental.mp3"],
      targetVol: 0.22,
      motif: "veHaaniyaan"
    },
    reasons: {
      key: "reasons",
      title: "Soft Piano",
      sub: "22 Reasons & Gallery",
      paths: ["audio/soft-piano.mp3", "assets/audio/soft-piano.mp3"],
      targetVol: 0.18,
      motif: "softPiano"
    },
    letter: {
      key: "letter",
      title: "Emotional Piano",
      sub: "The Gift Is My Time",
      paths: ["audio/emotional-piano.mp3", "assets/audio/emotional-piano.mp3"],
      targetVol: 0.15,
      motif: "emotionalPiano"
    },
    finale_tera_yaar: {
      key: "finale_tera_yaar",
      title: "Tera Yaar Hoon Main",
      sub: "Friendship Finale",
      paths: ["audio/tera-yaar-hoon-main.mp3", "assets/audio/tera-yaar-hoon-main.mp3"],
      targetVol: 0.25,
      motif: "teraYaar"
    },
    finale_naino: {
      key: "finale_naino",
      title: "Naino Se Naina",
      sub: "Special Memory",
      paths: ["audio/naino-se-naina-takraye.mp3", "assets/audio/naino-se-naina-takraye.mp3"],
      targetVol: 0.25,
      motif: "naino"
    }
  };

  var SECTION_MAP = {
    gate: "welcome", hero: "welcome", cake: "welcome",
    gallery: "reasons", roseMemory: "reasons", story: "reasons", reasons: "reasons", sky: "reasons",
    capsule: "letter", unsaid: "letter", counter: "letter", voice: "letter",
    letter: "letter", scratch: "letter", secret: "letter", countdown: "letter", gift: "letter",
    finale: "finale"
  };

  var activeTrackKey = "welcome";
  var currentSectionGroup = "welcome";
  var finaleChoice = "tera-yaar";
  try {
    var storedF = sessionStorage.getItem(FINALE_STORAGE_KEY);
    if (storedF) finaleChoice = storedF;
  } catch (e) {}

  var isMuted = false;
  var userStarted = false;
  var isDucked = false;
  var isHidden = false;

  var slotA = null, slotB = null;
  var activeSlot = "A";
  var failedPaths = {};
  var crossfadeInterval = null;

  var AC = window.AudioContext || window.webkitAudioContext;
  var synthCtx = null, synthGain = null, synthTimer = null, synthPlaying = false, activeMotif = "veHaaniyaan";

  var NOTES = {
    C3: 130.81, D3: 146.83, E3: 164.81, F3: 174.61, G3: 196.00, A3: 220.00, B3: 246.94,
    C4: 261.63, Cs4: 277.18, D4: 293.66, Ds4: 311.13, E4: 329.63, F4: 349.23, Fs4: 369.99, G4: 392.00, Gs4: 415.30, A4: 440.00, As4: 466.16, B4: 493.88,
    C5: 523.25, Cs5: 554.37, D5: 587.33, Ds5: 622.25, E5: 659.25, F5: 698.46, Fs5: 739.99, G5: 783.99, A5: 880.00, B5: 987.77
  };

  var MOTIFS = {
    veHaaniyaan: {
      tempo: 0.48,
      notes: [
        ["D4", 1, 0.08], ["G4", 1, 0.09], ["B4", 1, 0.09], ["A4", 1, 0.08],
        ["G4", 1.5, 0.09], ["E4", 1, 0.07], ["D4", 1.5, 0.08], ["G4", 2, 0.09],
        ["B4", 1, 0.08], ["C5", 1, 0.09], ["D5", 1.5, 0.09], ["B4", 1.5, 0.08],
        ["A4", 1, 0.07], ["G4", 1, 0.08], ["A4", 2.5, 0.08],
        ["G4", 1, 0.08], ["E4", 1, 0.07], ["D4", 1.5, 0.08], ["G4", 2.5, 0.09]
      ]
    },
    softPiano: {
      tempo: 0.52,
      notes: [
        ["C4", 1, 0.07], ["E4", 1, 0.08], ["G4", 1, 0.08], ["C5", 1.5, 0.08],
        ["B4", 1, 0.07], ["G4", 1, 0.07], ["A4", 1.5, 0.08], ["F4", 1.5, 0.07],
        ["D4", 1, 0.07], ["F4", 1, 0.07], ["A4", 1, 0.08], ["D5", 1.5, 0.08],
        ["C5", 1, 0.08], ["A4", 1, 0.07], ["G4", 2.5, 0.08],
        ["E4", 1, 0.07], ["G4", 1, 0.08], ["C5", 2, 0.08]
      ]
    },
    emotionalPiano: {
      tempo: 0.68,
      notes: [
        ["D3", 2, 0.08], ["A3", 1.5, 0.08], ["F4", 1.5, 0.08], ["E4", 1.5, 0.07],
        ["D4", 2.5, 0.08], ["Bb3", 2, 0.08], ["D4", 1.5, 0.08], ["F4", 2, 0.08],
        ["G4", 1.5, 0.07], ["F4", 1.5, 0.08], ["E4", 2.5, 0.07],
        ["C4", 2, 0.08], ["E4", 1.5, 0.08], ["G4", 2, 0.08], ["A4", 2.5, 0.08],
        ["D4", 3, 0.09]
      ]
    },
    teraYaar: {
      tempo: 0.54,
      notes: [
        ["E4", 1, 0.08], ["G4", 1, 0.09], ["A4", 1.5, 0.09], ["G4", 1, 0.08],
        ["E4", 1, 0.08], ["D4", 1, 0.07], ["C4", 1.5, 0.08], ["D4", 1, 0.08],
        ["E4", 2, 0.09], ["G4", 1, 0.08], ["A4", 1, 0.09], ["C5", 1.5, 0.09],
        ["B4", 1, 0.08], ["A4", 1.5, 0.08], ["G4", 2.5, 0.09],
        ["E4", 1, 0.08], ["D4", 1, 0.07], ["C4", 2.5, 0.09]
      ]
    },
    naino: {
      tempo: 0.52,
      notes: [
        ["G4", 1, 0.08], ["A4", 1, 0.09], ["C5", 1.5, 0.09], ["B4", 1, 0.08],
        ["A4", 1, 0.08], ["G4", 1.5, 0.08], ["E4", 1, 0.07], ["G4", 2, 0.09],
        ["C4", 1, 0.07], ["E4", 1, 0.08], ["G4", 1.5, 0.08], ["A4", 1, 0.08],
        ["G4", 1.5, 0.08], ["F4", 1, 0.07], ["E4", 2.5, 0.08]
      ]
    }
  };

  function initSynth() {
    if (synthCtx) return true;
    if (!AC) return false;
    try {
      synthCtx = new AC();
      synthGain = synthCtx.createGain();
      synthGain.gain.setValueAtTime(0, synthCtx.currentTime);
      synthGain.connect(synthCtx.destination);
      return true;
    } catch (e) {
      synthCtx = null;
      return false;
    }
  }

  function playSynthTone(freq, time, dur, gainLevel) {
    if (!synthCtx || !synthGain) return;
    try {
      var osc1 = synthCtx.createOscillator();
      var osc2 = synthCtx.createOscillator();
      var filter = synthCtx.createBiquadFilter();
      var noteGain = synthCtx.createGain();

      osc1.type = "triangle";
      osc1.frequency.setValueAtTime(freq, time);

      osc2.type = "sine";
      osc2.frequency.setValueAtTime(freq * 2, time);

      filter.type = "lowpass";
      filter.frequency.setValueAtTime(1800, time);

      var att = 0.025;
      noteGain.gain.setValueAtTime(0, time);
      noteGain.gain.linearRampToValueAtTime(gainLevel || 0.08, time + att);
      noteGain.gain.exponentialRampToValueAtTime(0.0005, time + dur * 1.45);

      osc1.connect(noteGain);
      osc2.connect(noteGain);
      noteGain.connect(filter);
      filter.connect(synthGain);

      osc1.start(time);
      osc2.start(time);
      osc1.stop(time + dur * 1.5);
      osc2.stop(time + dur * 1.5);
    } catch (e) {}
  }

  function scheduleMotif(motifKey) {
    if (!synthCtx) return;
    if (synthCtx.state === "suspended" && synthCtx.resume) {
      try { synthCtx.resume(); } catch (e) {}
    }
    clearTimeout(synthTimer);
    activeMotif = motifKey;
    var motif = MOTIFS[motifKey] || MOTIFS.veHaaniyaan;
    var now = synthCtx.currentTime + 0.08;
    var beat = motif.tempo;
    var totalTime = 0;

    for (var i = 0; i < motif.notes.length; i++) {
      var item = motif.notes[i];
      var f = NOTES[item[0]];
      var d = item[1] * beat;
      var g = item[2];
      if (f) playSynthTone(f, now + totalTime, d * 0.94, g);
      totalTime += d;
    }

    synthPlaying = true;
    synthTimer = setTimeout(function () {
      synthPlaying = false;
      if (!isMuted && userStarted && !isHidden) {
        scheduleMotif(activeMotif);
      }
    }, (totalTime + 2.2) * 1000);
  }

  function rampSynthGain(target, durationMs) {
    if (!synthCtx || !synthGain) return;
    try {
      var dur = (durationMs || 1000) / 1000;
      var now = synthCtx.currentTime;
      synthGain.gain.cancelScheduledValues(now);
      synthGain.gain.setValueAtTime(synthGain.gain.value, now);
      synthGain.gain.linearRampToValueAtTime(target, now + dur);
    } catch (e) {}
  }

  function stopSynth() {
    clearTimeout(synthTimer);
    synthPlaying = false;
    rampSynthGain(0, 400);
  }

  function createSlot() {
    try {
      var a = new Audio();
      a.loop = true;
      a.preload = "auto";
      a.volume = 0;
      return a;
    } catch (e) {
      return null;
    }
  }

  function getTargetVolume(trackKey) {
    var conf = TRACKS[trackKey] || TRACKS.welcome;
    if (isMuted) return 0;
    if (isDucked) return 0.03;
    return conf.targetVol;
  }

  function updateUI() {
    var b = document.getElementById("musicBtn");
    if (b) {
      b.classList.toggle("off", isMuted);
      b.setAttribute("aria-pressed", isMuted ? "false" : "true");
      b.setAttribute("aria-label", isMuted ? "Play the music" : "Mute the music");
    }
    var conf = TRACKS[activeTrackKey] || TRACKS.welcome;
    var titleEl = document.getElementById("musTitle");
    if (titleEl) titleEl.textContent = conf.title;
    var subEl = document.getElementById("musSub");
    if (subEl) subEl.textContent = conf.sub;

    var fTera = document.getElementById("btnFinaleTeraYaar");
    var fNaino = document.getElementById("btnFinaleNaino");
    if (fTera && fNaino) {
      fTera.classList.toggle("on", finaleChoice === "tera-yaar");
      fTera.setAttribute("aria-pressed", finaleChoice === "tera-yaar" ? "true" : "false");
      fNaino.classList.toggle("on", finaleChoice === "naino-se-naina");
      fNaino.setAttribute("aria-pressed", finaleChoice === "naino-se-naina" ? "true" : "false");
    }
    musicOn = !isMuted;
    musicStarted = userStarted;
  }

  function rampAudioVolume(audioEl, fromVol, toVol, durationMs, onDone) {
    if (!audioEl) { if (onDone) onDone(); return; }
    clearInterval(crossfadeInterval);
    var startTime = Date.now();
    var dur = durationMs || 2000;
    audioEl.volume = Math.max(0, Math.min(1, fromVol));
    crossfadeInterval = setInterval(function () {
      var elapsed = Date.now() - startTime;
      var p = Math.min(1, elapsed / dur);
      var cur = fromVol + (toVol - fromVol) * p;
      try { audioEl.volume = Math.max(0, Math.min(1, cur)); } catch (e) {}
      if (p >= 1) {
        clearInterval(crossfadeInterval);
        crossfadeInterval = null;
        if (onDone) onDone();
      }
    }, 40);
  }

  function crossfadeTo(newTrackKey, durationMs) {
    activeTrackKey = newTrackKey;
    updateUI();
    var conf = TRACKS[newTrackKey] || TRACKS.welcome;
    var targetVol = getTargetVolume(newTrackKey);
    var dur = durationMs || 2200;

    if (!slotA && !slotB) {
      initSynth();
      if (!isMuted && userStarted && !isHidden) {
        rampSynthGain(targetVol, dur);
        scheduleMotif(conf.motif);
      }
      return;
    }

    var incomingSlot = activeSlot === "A" ? slotB : slotA;
    var outgoingSlot = activeSlot === "A" ? slotA : slotB;

    var path = conf.paths[0];
    if (failedPaths[path]) {
      if (outgoingSlot) rampAudioVolume(outgoingSlot, outgoingSlot.volume, 0, dur, function () { outgoingSlot.pause(); });
      initSynth();
      if (!isMuted && userStarted && !isHidden) {
        rampSynthGain(targetVol, dur);
        scheduleMotif(conf.motif);
      }
      return;
    }

    if (incomingSlot) {
      incomingSlot.pause();
      incomingSlot.src = path;
      incomingSlot.currentTime = 0;
      incomingSlot.volume = 0;

      var playPromise = incomingSlot.play();
      if (playPromise && playPromise.catch) {
        playPromise.then(function () {
          stopSynth();
          if (outgoingSlot && outgoingSlot !== incomingSlot) {
            rampAudioVolume(outgoingSlot, outgoingSlot.volume, 0, dur, function () { outgoingSlot.pause(); });
          }
          rampAudioVolume(incomingSlot, 0, targetVol, dur, function () {
            activeSlot = activeSlot === "A" ? "B" : "A";
            musicEl = incomingSlot;
          });
        }).catch(function () {
          failedPaths[path] = true;
          if (outgoingSlot) rampAudioVolume(outgoingSlot, outgoingSlot.volume, 0, dur, function () { outgoingSlot.pause(); });
          initSynth();
          if (!isMuted && userStarted && !isHidden) {
            rampSynthGain(targetVol, dur);
            scheduleMotif(conf.motif);
          }
        });
      } else {
        initSynth();
        if (!isMuted && userStarted && !isHidden) {
          rampSynthGain(targetVol, dur);
          scheduleMotif(conf.motif);
        }
      }
    }
  }

  function resolveTrackForSection(secId) {
    if (!secId) return "welcome";
    var group = SECTION_MAP[secId] || "welcome";
    currentSectionGroup = group;
    if (group === "finale") {
      return finaleChoice === "naino-se-naina" ? "finale_naino" : "finale_tera_yaar";
    }
    return group;
  }

  function onSectionVisible(secId) {
    var targetTrack = resolveTrackForSection(secId);
    if (targetTrack !== activeTrackKey) {
      crossfadeTo(targetTrack, 2500);
    }
  }

  function start() {
    userStarted = true;
    musicStarted = true;
    var target = resolveTrackForSection(currentSectionGroup);
    crossfadeTo(target, 2500);
  }

  function toggle() {
    isMuted = !isMuted;
    try { sessionStorage.setItem(STORAGE_KEY, isMuted ? "0" : "1"); } catch (e) {}
    updateUI();
    if (isMuted) {
      stopSynth();
      var curSlot = activeSlot === "A" ? slotA : slotB;
      if (curSlot) rampAudioVolume(curSlot, curSlot.volume, 0, 600, function () { curSlot.pause(); });
      if (window.toast) toast("Music off", 1400);
    } else {
      userStarted = true;
      var curTrack = resolveTrackForSection(currentSectionGroup);
      crossfadeTo(curTrack, 2000);
      if (window.toast) toast("Music on", 1400);
    }
  }

  function duck(level) {
    isDucked = true;
    var duckVol = level || 0.03;
    rampSynthGain(duckVol, 600);
    var curSlot = activeSlot === "A" ? slotA : slotB;
    if (curSlot) rampAudioVolume(curSlot, curSlot.volume, duckVol, 600);
  }

  function unduck() {
    isDucked = false;
    var targetVol = getTargetVolume(activeTrackKey);
    rampSynthGain(targetVol, 1400);
    var curSlot = activeSlot === "A" ? slotA : slotB;
    if (curSlot) rampAudioVolume(curSlot, curSlot.volume, targetVol, 1400);
  }

  function onLetterOpen() {
    if (activeTrackKey !== "letter") {
      crossfadeTo("letter", 2000);
    }
  }

  function onGiftUnlock() {
    if (activeTrackKey !== "letter") {
      crossfadeTo("letter", 2000);
    }
  }

  function setFinaleChoice(choice) {
    finaleChoice = choice === "naino-se-naina" ? "naino-se-naina" : "tera-yaar";
    try { sessionStorage.setItem(FINALE_STORAGE_KEY, finaleChoice); } catch (e) {}
    updateUI();
    var target = finaleChoice === "naino-se-naina" ? "finale_naino" : "finale_tera_yaar";
    crossfadeTo(target, 2200);
    if (window.toast) toast("Now playing: " + (TRACKS[target] ? TRACKS[target].title : "Soundtrack"), 2000);
  }

  function onTabHidden() {
    isHidden = true;
    stopSynth();
    var curSlot = activeSlot === "A" ? slotA : slotB;
    if (curSlot) curSlot.pause();
  }

  function onTabVisible() {
    isHidden = false;
    if (!isMuted && userStarted) {
      crossfadeTo(activeTrackKey, 1600);
    }
  }

  function initSectionObserver() {
    var sectionIds = [
      "gate", "hero", "cake",
      "gallery", "roseMemory", "story", "reasons", "sky",
      "capsule", "unsaid", "counter", "voice", "letter", "scratch", "secret", "countdown", "gift",
      "finale"
    ];
    if (!("IntersectionObserver" in window)) return;
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          onSectionVisible(entry.target.id);
        }
      });
    }, {
      rootMargin: "-20% 0px -40% 0px",
      threshold: [0.15, 0.4]
    });

    sectionIds.forEach(function (id) {
      var el = document.getElementById(id);
      if (el) observer.observe(el);
    });
  }

  function init() {
    slotA = createSlot();
    slotB = createSlot();
    musicEl = slotA;

    try {
      var pref = sessionStorage.getItem(STORAGE_KEY);
      if (pref !== null) isMuted = (pref === "0");
    } catch (e) {}

    updateUI();
    initSectionObserver();

    document.addEventListener("visibilitychange", function () {
      if (document.hidden) onTabHidden();
      else onTabVisible();
    });

    var fTera = document.getElementById("btnFinaleTeraYaar");
    if (fTera) fTera.addEventListener("click", function () { setFinaleChoice("tera-yaar"); });
    var fNaino = document.getElementById("btnFinaleNaino");
    if (fNaino) fNaino.addEventListener("click", function () { setFinaleChoice("naino-se-naina"); });
  }

  return {
    init: init,
    start: start,
    toggle: toggle,
    pause: function () { isMuted = true; updateUI(); stopSynth(); if (slotA) slotA.pause(); if (slotB) slotB.pause(); },
    resume: function () { isMuted = false; updateUI(); start(); },
    paint: updateUI,
    onSectionVisible: onSectionVisible,
    onLetterOpen: onLetterOpen,
    onGiftUnlock: onGiftUnlock,
    setFinaleChoice: setFinaleChoice,
    duck: duck,
    unduck: unduck,
    getTrack: function () { return TRACKS[activeTrackKey]; }
  };
})();

function readPref() { try { var v = sessionStorage.getItem("chakor-music"); return v === null ? null : v === "1"; } catch (e) { return null; } }
function writePref(v) { try { sessionStorage.setItem("chakor-music", v ? "1" : "0"); } catch (e) {} }
function paintMusic() { MUSIC_MGR.paint(); }
function playMusic() { MUSIC_MGR.resume(); }
function stopMusic() { MUSIC_MGR.pause(); }
function startMusic() { MUSIC_MGR.start(); }
function toggleMusic() { MUSIC_MGR.toggle(); }
function initMusic() { MUSIC_MGR.init(); }
"""

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page()
    page.evaluate(JS_CODE)
    print("MUSIC_MGR successfully parsed and executed in Chromium!")
    browser.close()
