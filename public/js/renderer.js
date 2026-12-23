/* ===========================================================================
   public/js/renderer.js
   Loads published (or authenticated draft preview) site configuration JSON
   and safely applies metadata, section ordering/visibility, and text content.
   =========================================================================== */
(function () {
  "use strict";

  var DEFAULT_JSON_URL = "./public/data/default-content.json";
  var PUBLIC_API_URL = "/api/content";
  var DRAFT_API_URL = "/api/admin/draft";
  var USE_BACKEND_API = true;

  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }

  function ordinal(n) {
    var num = parseInt(n, 10);
    if (isNaN(num)) return String(n || "");
    var s = ["th", "st", "nd", "rd"], v = num % 100;
    return num + (s[(v - 20) % 100] || s[(v - 20) % 10] || s[v] || s[0]);
  }

  function formatTokens(str, vars) {
    if (str == null) return "";
    return String(str)
      .replace(/\{name\}/g, vars.name)
      .replace(/\{age\}/g, String(vars.age))
      .replace(/\{ordinalAge\}/g, vars.ordinalAge)
      .replace(/\{count\}/g, String(vars.count));
  }

  function safeUrl(u) {
    if (!u || typeof u !== "string") return "";
    var t = u.trim();
    if (!t) return "";
    if (/^(javascript|vbscript|data:text\/html)/i.test(t)) return "";
    if (/^(https?:|blob:|\/|\.{1,2}\/|data:image\/(?:png|jpe?g|webp|gif|svg\+xml))/i.test(t)) return t;
    if (/^[a-z0-9_\-\/\.]+$/i.test(t)) return t;
    return "";
  }

  function setText(sel, val, root) {
    var el = $(sel, root);
    if (el && val != null) el.textContent = String(val);
    return el;
  }

  function setAttr(sel, attr, val, root) {
    var el = $(sel, root);
    if (el && val != null) el.setAttribute(attr, String(val));
    return el;
  }

  function isPreviewMode() {
    try {
      var p = new URLSearchParams(window.location.search);
      return p.get("preview") === "draft";
    } catch (e) {
      return false;
    }
  }

  function fetchJson(url, opts) {
    return fetch(url, opts || { credentials: "same-origin", cache: "no-store" }).then(function (res) {
      if (!res.ok) {
        var err = new Error("HTTP " + res.status);
        err.status = res.status;
        throw err;
      }
      var ct = res.headers.get("content-type") || "";
      if (ct.indexOf("json") === -1) {
        var err2 = new Error("Non-JSON response");
        err2.status = 404;
        throw err2;
      }
      return res.json();
    });
  }

  function showLoadState(msg, isError) {
    var el = $("#siteLoadOverlay");
    if (!el) return;
    var p = $("#siteLoadMsg");
    var btn = $("#siteLoadRetry");
    if (p) p.textContent = msg;
    if (btn) btn.hidden = !isError;
    el.classList.toggle("error", !!isError);
    el.hidden = false;
    el.style.display = "flex";
  }

  function hideLoadState() {
    var el = $("#siteLoadOverlay");
    if (!el) return;
    el.classList.add("fade-out");
    setTimeout(function () {
      el.hidden = true;
      el.style.display = "none";
      el.classList.remove("fade-out");
    }, 280);
  }

  function loadConfig() {
    if (!USE_BACKEND_API) {
      return fetchJson(DEFAULT_JSON_URL);
    }
    var preview = isPreviewMode();
    if (preview) {
      return fetchJson(DRAFT_API_URL).then(function (payload) {
        return (payload && payload.data && payload.data.schemaVersion) ? payload.data : payload;
      }).catch(function (err) {
        if (err && err.status === 401) {
          throw new Error("Please log in to the admin panel to preview your draft.");
        }
        if (err && (err.status === 404 || err.message === "Non-JSON response")) {
          return fetchJson(DEFAULT_JSON_URL);
        }
        throw err;
      });
    }
    return fetchJson(PUBLIC_API_URL).catch(function () {
      return fetchJson(DEFAULT_JSON_URL);
    });
  }

  function buildVars(cfg) {
    var meta = (cfg && cfg.meta) || {};
    var reasons = (((cfg && cfg.content) || {}).reasons || {}).items || [];
    var ageVal = parseInt(meta.age, 10);
    if (isNaN(ageVal) || ageVal < 0) ageVal = 0;
    return {
      name: meta.name != null ? String(meta.name) : "Your Name",
      age: ageVal,
      ordinalAge: ordinal(ageVal),
      count: reasons.length
    };
  }

  function applyHeadAndChrome(cfg, vars) {
    var meta = cfg.meta || {};
    if (meta.title) document.title = formatTokens(meta.title, vars);
    var desc = $('meta[name="description"]');
    if (desc && meta.description != null) desc.setAttribute("content", formatTokens(meta.description, vars));
    var tc = $('meta[name="theme-color"]');
    if (tc && meta.themeColor) tc.setAttribute("content", meta.themeColor);

    var dockBtn = $("#chaptersBtn");
    if (dockBtn && meta.dockTitle != null) {
      dockBtn.innerHTML = "";
      var heart = document.createElement("span");
      heart.className = "heart";
      heart.setAttribute("aria-hidden", "true");
      heart.textContent = "\u2661";
      dockBtn.appendChild(heart);
      dockBtn.appendChild(document.createTextNode(formatTokens(meta.dockTitle, vars)));
    }
    setText("#sheetPanel h3", (meta.dockTitle || "little moments") + " \u2661");
    setText("#sheetClose", meta.sheetClose || "close \u2661");
  }

  function applySectionOrderAndVisibility(cfg) {
    var main = $("#exp");
    if (!main || !Array.isArray(cfg.sections)) return [];

    var seen = {};
    var ordered = [];
    cfg.sections.forEach(function (s) {
      if (!s || !s.id || seen[s.id]) return;
      seen[s.id] = true;
      ordered.push({ id: s.id, label: s.label || s.id, visible: s.visible !== false });
    });

    // Keep sibling modal overlays paired with their owning sections
    var climax = $("#reasonsClimaxCard");
    var lightbox = $("#galleryLightbox");

    ordered.forEach(function (s) {
      var node = document.getElementById(s.id);
      if (!node) return;
      node.hidden = !s.visible;
      node.style.display = s.visible ? "" : "none";
      node.dataset.secHidden = s.visible ? "0" : "1";
      main.appendChild(node);
      if (s.id === "gallery" && lightbox) {
        main.appendChild(lightbox);
      }
      if (s.id === "reasons" && climax) {
        main.appendChild(climax);
        if (!s.visible) {
          climax.classList.remove("active");
          climax.style.display = "none";
        } else {
          climax.style.display = "";
        }
      }
    });

    return ordered;
  }

  function applyStaticCopy(cfg, vars) {
    var c = cfg.content || {};
    var f = function (s) { return formatTokens(s, vars); };

    // Gate
    var g = cfg.gate || {};
    setAttr("#gate", "aria-label", f(g.ariaLabel || "Your gift"));
    setText("#gateLede", f(g.lede));
    setText(".gate-hint", f(g.hint));
    setText("#gateAge", vars.age);
    setText(".gate-ready", f(g.readyText));

    // Hero
    var h = c.hero || {};
    setAttr("#hero", "aria-label", f(h.ariaLabel || "Birthday greeting"));
    setText("#hero .hero-note", f(h.note));
    setText("#hero .hero-caption-hand", f(h.photoCaption));
    setText("#heroAge", vars.age);
    setAttr("#hero .age-badge", "aria-label", vars.ordinalAge + " milestone");
    var msLbl = $("#hero .has-label");
    if (msLbl && h.milestoneLabel != null) {
      msLbl.innerHTML = "";
      msLbl.appendChild(document.createTextNode(f(h.milestoneLabel) + " "));
      var ah = document.createElement("span");
      ah.className = "age-heart";
      ah.textContent = "\u2661";
      msLbl.appendChild(ah);
    }
    setText("#hero .hero-hand", f(h.handLine));
    setText("#hero .hero-lede", f(h.lede));
    setText("#hero .hero-whisper", f(h.whisper));
    setText("#heroScroll .hs-text", f(h.scrollText));

    // Cake
    var ck = c.cake || {};
    setAttr("#cake", "aria-label", f(ck.ariaLabel || "Birthday cake"));
    setText("#cake .eyebrow", f(ck.eyebrow));
    setText("#cake .h-sec", f(ck.heading));
    setText("#cake .lede", f(ck.lede));

    // Gallery
    var gl = c.gallery || {};
    setAttr("#gallery", "aria-label", f(gl.ariaLabel || "Photo gallery"));
    setText("#gallery .eyebrow", f(gl.eyebrow));
    setText("#gallery .h-sec", f(gl.heading));
    setText("#gallery .whisper", f(gl.whisper));
    setText("#gallery .gal-hint", f(gl.hint));

    // Rose Memory
    var rm = c.roseMemory || {};
    setAttr("#roseMemory", "aria-label", f(rm.ariaLabel || "A little memory"));
    setText("#roseMemory .eyebrow", f(rm.eyebrow));
    setText("#roseMemory .h-sec", f(rm.heading));
    setText("#roseMemory .lede", f(rm.lede));
    setText("#roseMemory .whisper", f(rm.whisper));

    // Story
    var st = c.story || {};
    setAttr("#story", "aria-label", f(st.ariaLabel || "Our story"));
    setText("#story .eyebrow", f(st.eyebrow));
    setText("#story .h-sec", f(st.heading));
    setText("#story .lede", f(st.lede));
    setText("#story .whisper", f(st.whisper));

    // Reasons intro & climax
    var rs = c.reasons || {};
    setAttr("#reasons", "aria-label", f(rs.ariaLabel || (vars.count + " reasons")));
    setText("#reasonsIntro .eyebrow", f(rs.eyebrow));
    setText("#reasonsIntro .whisper", f(rs.whisper));
    setText("#reasonsIntro .h-sec", f(rs.heading));
    setText("#reasonsIntro .reasons-hand", f(rs.hand));
    setText("#startReasonsBtn span", f(rs.startButton));
    setText("#reasonsClimaxCard .climax-hand-top", f(rs.climaxTop));
    setText("#reasonsClimaxCard .climax-sub", f(rs.climaxSub));
    setText("#reasonsClimaxCard .climax-h2", f(rs.climaxTitle));
    setText("#climaxContinueBtn", f(rs.climaxButton));

    // Sky
    var sk = c.sky || {};
    setAttr("#sky", "aria-label", f(sk.ariaLabel || "Wishing sky"));
    setText("#sky .eyebrow", f(sk.eyebrow));
    setText("#sky .sky-title", f(sk.heading));
    setText("#sky .sky-hand-sub", f(sk.sub));
    setText("#sky .orb-label", f(sk.orbLabel));
    setText("#skyWishBtn .btn-text", f(sk.buttonText));
    setText("#skyWish", f(sk.idleText));
    setText("#skyCountText", f(sk.countPlural || "wishes sent"));
    var eno = $("#skyEmotionalNote p");
    if (eno && (sk.emotionalNoteLine1 != null || sk.emotionalNoteLine2 != null)) {
      eno.innerHTML = "";
      eno.appendChild(document.createTextNode(f(sk.emotionalNoteLine1 || "")));
      if (sk.emotionalNoteLine2) {
        eno.appendChild(document.createElement("br"));
        eno.appendChild(document.createTextNode(f(sk.emotionalNoteLine2)));
      }
    }

    // Capsule
    var cp = c.capsule || {};
    setAttr("#capsule", "aria-label", f(cp.ariaLabel || "Memory capsule"));
    setText("#capsule .eyebrow", f(cp.eyebrow));
    setText("#capsule .h-sec", f(cp.heading));
    setText("#capCard .cap-note", f(cp.note));
    setText("#capCard .cap-title", f(cp.vaultTitle));
    setText("#capCard .cap-text", f(cp.vaultText));
    setText("#capBtn", f(cp.buttonText));

    // Unsaid
    var un = c.unsaid || {};
    setAttr("#unsaid", "aria-label", f(un.ariaLabel || "Things I never say enough"));
    setText("#unsaid .hdr-text", f(un.eyebrow));
    setText("#unsaidNextBtn .unsaid-next-text", f(un.nextText));

    // Counter
    var ct = c.counter || {};
    setAttr("#counter", "aria-label", f(ct.ariaLabel || "Milestone counter"));
    setText("#counter .eyebrow", f(ct.eyebrow));
    setText("#counter .h-sec", f(ct.heading));
    setText("#counter .counter-sub", f(ct.sub));
    setText("#counter .counter-exact-date", f(ct.exactDateLabel));
    setText("#counterAlt p", f(ct.emptyText));
    setText("#counter .counter-love-note .hand.lg", f(ct.noteHeading));
    setText("#counter .counter-note-body", f(ct.noteBody));
    setText("#counter .counter-still", f(ct.noteStill));
    setText("#counter .counter-line", f(ct.footerLine));

    // Voice
    var vn = c.voice || {};
    var vc = vn.card || {};
    setAttr("#voice", "aria-label", f(vn.ariaLabel || "A voice note"));
    setText("#voice .voice-eyebrow", f(vn.eyebrow));
    setText("#voice .voice-title", f(vn.heading));
    setText("#voice .voice-subtitle", f(vn.subtitle));
    setText("#vnStatusText", f(vn.idleStatus));
    setText("#vnInstruction", f(vn.instruction));
    setText("#vnSealed .hand.sm", f(vn.sealedTitle));
    var sealedLede = $("#vnSealed .lede");
    if (sealedLede && vn.sealedSub != null) sealedLede.textContent = f(vn.sealedSub);
    setText("#vnReadNoteFromSealed", f(vn.sealedBtn));
    setText("#vnSendHeartBtn .btn-text", f(vn.heartBtn));
    setText("#vnHeartToast", f(vn.heartToast));
    setText("#vnLetterNote .vn-note-seal-text", f(vc.stamp));
    setText("#vnLetterNote .apprec-title", f(vc.title));
    setText("#vnLetterNote .apprec-subtitle", f(vc.subtitle));
    setText("#vnLetterNote .vn-note-sig", f(vc.signature));
    var apprecBody = $("#vnLetterNote .apprec-body");
    if (apprecBody) {
      apprecBody.innerHTML = "";
      if (vc.salutation) {
        var sal = document.createElement("p");
        sal.className = "vn-note-p apprec-salutation";
        sal.textContent = f(vc.salutation);
        apprecBody.appendChild(sal);
      }
      var paras = Array.isArray(vc.paragraphs) ? vc.paragraphs : [];
      paras.forEach(function (t, i) {
        var p = document.createElement("p");
        p.className = "vn-note-p" + (i === paras.length - 1 ? " apprec-lead-in" : "");
        p.textContent = f(t);
        apprecBody.appendChild(p);
      });
      if (vc.coreText) {
        var coreBox = document.createElement("div");
        coreBox.className = "apprec-core-box";
        var coreP = document.createElement("p");
        coreP.className = "apprec-core-text";
        coreP.textContent = f(vc.coreText);
        coreBox.appendChild(coreP);
        apprecBody.appendChild(coreBox);
      }
      if (vc.highlightLine) {
        var hiBox = document.createElement("div");
        hiBox.className = "apprec-emotional-highlight";
        var hiP = document.createElement("p");
        hiP.className = "apprec-highlight-line";
        hiP.textContent = f(vc.highlightLine);
        hiBox.appendChild(hiP);
        apprecBody.appendChild(hiBox);
      }
      if (vc.closing) {
        var clP = document.createElement("p");
        clP.className = "vn-note-p apprec-closing";
        clP.textContent = f(vc.closing);
        apprecBody.appendChild(clP);
      }
    }

    // Letter
    var lt = c.letter || {};
    setAttr("#letter", "aria-label", f(lt.ariaLabel || "A letter for you"));
    var ltEye = $("#letter .eyebrow span:nth-child(2)");
    if (ltEye && lt.eyebrow != null) ltEye.textContent = f(lt.eyebrow);
    setText("#letter .h-sec", f(lt.heading));
    setText("#letter .whisper", f(lt.whisper));
    setText("#letter .env-address", f(lt.envelopeAddress));
    var envHint = $("#envHint");
    if (envHint && (lt.hint != null || lt.hintCue != null)) {
      envHint.innerHTML = "";
      envHint.appendChild(document.createTextNode(f(lt.hint || "") + " "));
      var tcSpan = document.createElement("span");
      tcSpan.className = "tap-cue";
      tcSpan.textContent = f(lt.hintCue || "");
      envHint.appendChild(tcSpan);
    }
    setText("#letterPaper .paper-badge", f(lt.badge));
    setText("#letterPaper .paper-stamp", f(lt.stamp));

    // Scratch
    var sc = c.scratch || {};
    setAttr("#scratch", "aria-label", f(sc.ariaLabel || "Scratch card"));
    setText("#scratch .eyebrow", f(sc.eyebrow));
    setText("#scratch .h-sec", f(sc.heading));
    setText("#scratchStat", f(sc.hint));

    // Secret
    var sr = c.secret || {};
    setAttr("#secret", "aria-label", f(sr.ariaLabel || "A hidden surprise"));
    setText("#secret .eyebrow", f(sr.eyebrow));
    setText("#secret .h-sec", f(sr.heading));
    setText("#holdHint", f(sr.hint));

    // Countdown
    var cd = c.countdown || {};
    setAttr("#countdown", "aria-label", f(cd.ariaLabel || "Live age time capsule"));
    setText("#ageBadge", f(cd.badge));
    setText("#ageTitle", f(cd.heading));
    setText("#ageSubtitle", f(cd.subtitle));
    setText("#countdown .age-hero-tag", f(cd.heroTag));
    setText("#countdown .age-hero-note span", f(cd.heroNote));
    setText("#countdown .atl-start .atl-date", f(cd.startDateLabel));
    setText("#countdown .atl-start .atl-desc", f(cd.startDesc));
    setText("#countdown .atl-end .atl-date", f(cd.endDateLabel));
    setText("#countdown .atl-end .atl-desc", f(cd.endDesc));
    setText("#countdown .adh-badge", f(cd.daysBadge));
    setText("#countdown .adh-lbl", f(cd.daysLabel));
    setText("#countdown .adh-sub", f(cd.daysSub));
    setText("#countdown .adh-born-main", f(cd.bornLabel));
    setText("#countdown .age-personal-msg", f(cd.footerMsg));
    setText("#countdown .age-still-counting", f(cd.footerNote));
    setText("#cdRibbon", f(cd.lockedRibbon));
    setText("#cdTitle", f(cd.lockedTitle));

    // Gift
    var gf = c.gift || {};
    setAttr("#gift", "aria-label", f(gf.ariaLabel || "A special gift"));
    setText("#gift .gift-eyebrow", f(gf.eyebrow));
    setText("#giftLockedHeading", f(gf.heading));
    setText("#gift .gift-subhead", f(gf.subhead));
    setText("#gift .gift-prompt", f(gf.prompt));
    setText("#giftUnlockBtn", f(gf.unlockButton));
    setText("#giftRevealedPanel .letter-eyebrow", f(gf.revealedEyebrow));
    setText("#giftRevealedHeading", f(gf.revealedTitle));
    var giftBody = $("#giftRevealedPanel .letter-body");
    if (giftBody) {
      giftBody.innerHTML = "";
      var lineIdx = 2;
      (Array.isArray(gf.revealedParagraphs) ? gf.revealedParagraphs : []).forEach(function (t) {
        var p = document.createElement("p");
        p.className = "letter-p letter-line";
        p.setAttribute("data-line", String(lineIdx++));
        p.textContent = f(t);
        giftBody.appendChild(p);
      });
      if (gf.revealedClimax) {
        var cpEl = document.createElement("p");
        cpEl.className = "letter-p letter-climax letter-line";
        cpEl.setAttribute("data-line", String(lineIdx++));
        var span = document.createElement("span");
        span.className = "letter-climax-text";
        span.textContent = f(gf.revealedClimax);
        cpEl.appendChild(span);
        giftBody.appendChild(cpEl);
      }
      var div = document.createElement("div");
      div.className = "letter-divider letter-line";
      div.setAttribute("data-line", String(lineIdx++));
      div.setAttribute("aria-hidden", "true");
      var bl = document.createElement("span");
      bl.className = "divider-bloom";
      bl.textContent = "\u2661";
      div.appendChild(bl);
      giftBody.appendChild(div);
      if (gf.revealedSignoff) {
        var ft = document.createElement("div");
        ft.className = "letter-footer letter-line";
        ft.setAttribute("data-line", String(lineIdx++));
        var fc = document.createElement("p");
        fc.className = "letter-final-call";
        fc.textContent = f(gf.revealedSignoff) + " ";
        var rose = document.createElement("span");
        rose.className = "letter-rose-icon";
        rose.setAttribute("aria-hidden", "true");
        rose.textContent = "\uD83C\uDF37";
        fc.appendChild(rose);
        ft.appendChild(fc);
        giftBody.appendChild(ft);
      }
    }

    // Finale
    var fn = c.finale || {};
    setAttr("#finale", "aria-label", f(fn.ariaLabel || "Finale"));
    setText("#fin1", f(fn.big));
    setText("#fin2", f(fn.midTemplate));
    setText("#fin3", f(fn.hand1));
    setText("#fin4", f(fn.hand2));
    setText("#btnReplay", f(fn.replayButton));
  }

  var DEFAULT_THEME_COLORS = {
    bgBase: "#FFF8F6",
    bgPure: "#FFFDFB",
    bgSoft: "#FAD1DC",
    bgBlush: "#F9C5D1",
    primary: "#ED8FA8",
    accent: "#FF8FAF",
    peony: "#F7B6C8",
    cream: "#FFF0E8",
    champagne: "#F6D7C8",
    leaf: "#9FB398",
    sage: "#B9C9B0",
    inkPrimary: "#5B414B",
    inkSecondary: "#6F545E",
    inkMuted: "#8C6C78"
  };
  var DEFAULT_FONTS = {
    heading: "Cormorant Garamond",
    body: "Inter",
    handwriting: "Caveat"
  };

  function ensureGoogleFonts(fonts) {
    var needed = [];
    var already = { "Inter": 1, "Cormorant Garamond": 1, "Playfair Display": 1, "Caveat": 1, "Dancing Script": 1 };
    [fonts.heading, fonts.body, fonts.handwriting].forEach(function (name) {
      if (name && !already[name] && needed.indexOf(name) === -1) needed.push(name);
    });
    if (!needed.length) return;
    var existing = document.getElementById("dynamicThemeFonts");
    var q = needed.map(function (n) {
      return "family=" + encodeURIComponent(n).replace(/%20/g, "+") + ":wght@400;500;600;700";
    }).join("&");
    var href = "https://fonts.googleapis.com/css2?" + q + "&display=swap";
    if (existing) {
      if (existing.getAttribute("href") !== href) existing.setAttribute("href", href);
      return;
    }
    var link = document.createElement("link");
    link.id = "dynamicThemeFonts";
    link.rel = "stylesheet";
    link.href = href;
    document.head.appendChild(link);
  }

  function applyTheme(cfg) {
    var theme = (cfg && cfg.theme) || {};
    var colors = Object.assign({}, DEFAULT_THEME_COLORS, theme.colors || {});
    var fonts = Object.assign({}, DEFAULT_FONTS, theme.fonts || {});
    var root = document.documentElement;

    var colorsChanged = Object.keys(DEFAULT_THEME_COLORS).some(function (k) {
      return String(colors[k] || "").toUpperCase() !== DEFAULT_THEME_COLORS[k].toUpperCase();
    });
    var fontsChanged = Object.keys(DEFAULT_FONTS).some(function (k) {
      return String(fonts[k] || "") !== DEFAULT_FONTS[k];
    });

    if (!colorsChanged && !fontsChanged) {
      root.removeAttribute("data-custom-theme");
      return;
    }

    if (colorsChanged) {
      root.setAttribute("data-custom-theme", "1");
      var map = {
        "--w-warm": colors.bgBase,
        "--w-pure": colors.bgPure,
        "--p-baby": colors.bgSoft,
        "--p-blush": colors.bgBlush,
        "--p-rose": colors.primary,
        "--p-hot": colors.accent,
        "--p-soft": colors.peony,
        "--a": colors.primary,
        "--rose": colors.primary,
        "--f-rose": colors.primary,
        "--rose2": colors.peony,
        "--f-peony": colors.peony,
        "--peony": colors.peony,
        "--baby": colors.bgSoft,
        "--f-softpink": colors.bgSoft,
        "--blush": colors.bgBlush,
        "--f-blush": colors.bgBlush,
        "--cream": colors.cream,
        "--c-cream": colors.cream,
        "--f-cream": colors.cream,
        "--champ": colors.champagne,
        "--c-champ": colors.champagne,
        "--f-champ": colors.champagne,
        "--leaf": colors.leaf,
        "--b-muted": colors.leaf,
        "--sage": colors.sage,
        "--b-sage": colors.sage,
        "--i-1": colors.inkPrimary,
        "--i-2": colors.inkSecondary,
        "--i-3": colors.inkMuted,
        "--ink1": colors.inkPrimary,
        "--ink2": colors.inkSecondary,
        "--ink3": colors.inkMuted,
        "--bg0": colors.bgBase,
        "--bg1": colors.bgPure,
        "--bg2": colors.bgSoft,
        "--bg3": colors.bgBlush
      };
      Object.keys(map).forEach(function (k) {
        if (map[k]) root.style.setProperty(k, map[k]);
      });
      var tc = $('meta[name="theme-color"]');
      if (tc && colors.bgBase) tc.setAttribute("content", colors.bgBase);
    }

    ensureGoogleFonts(fonts);
    if (fonts.heading) {
      var serifStack = "'" + fonts.heading.replace(/'/g, "") + "', Georgia, serif";
      root.style.setProperty("--f-serif", serifStack);
      root.style.setProperty("--f-display", serifStack);
    }
    if (fonts.body) {
      var bodyStack = "'" + fonts.body.replace(/'/g, "") + "', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif";
      root.style.setProperty("--f-ui", bodyStack);
      root.style.setProperty("--f-sans", bodyStack);
    }
    if (fonts.handwriting) {
      var handStack = "'" + fonts.handwriting.replace(/'/g, "") + "', 'Segoe Script', cursive";
      root.style.setProperty("--f-hand", handStack);
    }
  }

  window.SITE_RENDERER = {
    ordinal: ordinal,
    formatTokens: formatTokens,
    safeUrl: safeUrl,
    buildVars: buildVars,
    applyHeadAndChrome: applyHeadAndChrome,
    applyTheme: applyTheme,
    applySectionOrderAndVisibility: applySectionOrderAndVisibility,
    applyStaticCopy: applyStaticCopy,
    hideLoadState: hideLoadState,
    showLoadState: showLoadState,
    loadConfig: loadConfig,
    isPreviewMode: isPreviewMode
  };

  document.addEventListener("DOMContentLoaded", function () {
    var retry = $("#siteLoadRetry");
    if (retry) retry.addEventListener("click", function () { window.location.reload(); });
  });
})();
