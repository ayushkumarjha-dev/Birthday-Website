/* ===========================================================================
   admin/admin.js — Plain-English Admin Panel (Step 3: Auth, Editors & Media)
   =========================================================================== */
(function () {
  "use strict";

  var MAX_AUDIO_BYTES = 4400000; // Safe margin below Vercel's 4.5 MB limit
  var MAX_IMAGE_DIM = 1600;
  var IMAGE_QUALITY = 0.82;

  var state = {
    tab: "general",
    draft: null,
    meta: {},
    dirty: false,
    saving: false,
    saveTimer: 0,
    previewOpen: false,
    previewConfirmed: false,
  };

  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }

  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        var v = attrs[k];
        if (v == null || v === false) return;
        if (k === "class") node.className = v;
        else if (k === "text") node.textContent = String(v);
        else if (k === "value") node.value = String(v);
        else if (k === "checked") node.checked = !!v;
        else if (k.indexOf("on") === 0 && typeof v === "function") node.addEventListener(k.slice(2), v);
        else node.setAttribute(k, v === true ? "" : String(v));
      });
    }
    if (Array.isArray(children)) {
      children.forEach(function (c) {
        if (c == null || c === false) return;
        node.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
      });
    }
    return node;
  }

  var toastTimer = 0;
  function showToast(msg, isError) {
    var t = $("#adminToast");
    if (!t) return;
    t.textContent = String(msg);
    t.classList.toggle("error", !!isError);
    t.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.hidden = true; }, isError ? 4600 : 2600);
  }

  function formatSize(bytes) {
    if (!bytes || !isFinite(bytes)) return "";
    if (bytes < 1024 * 1024) return Math.round(bytes / 1024) + " KB";
    var mb = bytes / (1024 * 1024);
    return (mb >= 10 ? mb.toFixed(0) : mb.toFixed(1).replace(/\.0$/, "")) + " MB";
  }

  function setStatus(kind, text) {
    var pill = $("#saveStatus");
    if (!pill) return;
    pill.className = "status-pill " + kind;
    pill.textContent = text;
  }

  function showValidationErrors(errors) {
    var b = $("#validationBanner");
    if (!b) return;
    if (!errors || !errors.length) {
      b.hidden = true;
      b.textContent = "";
      return;
    }
    b.innerHTML = "";
    b.appendChild(el("strong", { text: "Please fix these issues:" }));
    var ul = el("ul", { style: "margin:6px 0 0;padding-left:18px" });
    errors.forEach(function (e) { ul.appendChild(el("li", { text: e })); });
    b.appendChild(ul);
    b.hidden = false;
  }

  /* ---------------------------------------------------------------------------
     API & Session
     --------------------------------------------------------------------------- */
  function apiFetch(url, opts) {
    var o = Object.assign({ credentials: "same-origin", cache: "no-store" }, opts || {});
    return fetch(url, o).then(function (res) {
      return res.json().catch(function () { return {}; }).then(function (data) {
        if (!res.ok) {
          var err = new Error(data.error || ("Request failed (" + res.status + ")"));
          err.status = res.status;
          err.details = data.details || [];
          throw err;
        }
        return data;
      });
    });
  }

  function markDirty() {
    state.dirty = true;
    state.previewConfirmed = false;
    setStatus("dirty", "Unsaved changes…");
    clearTimeout(state.saveTimer);
    state.saveTimer = setTimeout(function () { saveDraft(true); }, 900);
    updateReasonsBadge();
  }

  function saveDraft(isAuto) {
    if (!state.draft || state.saving) return Promise.resolve();
    clearTimeout(state.saveTimer);
    state.saving = true;
    setStatus("saving", "Saving draft…");
    return apiFetch("/api/admin/draft", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ data: state.draft }),
    }).then(function (res) {
      state.saving = false;
      state.dirty = false;
      state.meta = res.meta || state.meta;
      setStatus("saved", "Draft saved");
      showValidationErrors([]);
      populatePreviewJump();
      if (state.previewOpen) refreshPreview();
      if (!isAuto) showToast("Draft saved.");
    }).catch(function (err) {
      state.saving = false;
      if (err.status === 401) {
        showLogin("Your session expired. Please sign in again.");
        return;
      }
      setStatus("error", "Save failed");
      showValidationErrors(err.details && err.details.length ? err.details : [err.message]);
      showToast(err.message, true);
    });
  }

  function updateReasonsBadge() {
    var b = $("#navReasonsCount");
    var items = (((state.draft || {}).content || {}).reasons || {}).items || [];
    if (b) b.textContent = String(items.length);
  }

  /* ---------------------------------------------------------------------------
     Image Compression & Raw-Binary Media Upload
     --------------------------------------------------------------------------- */
  function compressImage(file) {
    return new Promise(function (resolve) {
      if (!file || !/^image\//i.test(file.type)) { resolve(file); return; }
      var origSize = file.size;
      var loadImg = window.createImageBitmap
        ? createImageBitmap(file).then(function (bmp) { return { img: bmp, w: bmp.width, h: bmp.height, close: function () { if (bmp.close) bmp.close(); } }; })
        : new Promise(function (res, rej) {
            var img = new Image();
            var url = URL.createObjectURL(file);
            img.onload = function () { URL.revokeObjectURL(url); res({ img: img, w: img.naturalWidth, h: img.naturalHeight, close: function () {} }); };
            img.onerror = function () { URL.revokeObjectURL(url); rej(new Error("Could not decode image")); };
            img.src = url;
          });

      loadImg.then(function (loaded) {
        var scale = Math.min(1, MAX_IMAGE_DIM / Math.max(loaded.w, loaded.h));
        var tw = Math.max(1, Math.round(loaded.w * scale));
        var th = Math.max(1, Math.round(loaded.h * scale));
        var canvas = document.createElement("canvas");
        canvas.width = tw;
        canvas.height = th;
        var ctx = canvas.getContext("2d");
        ctx.drawImage(loaded.img, 0, 0, tw, th);
        loaded.close();

        var toBlob = function (type) {
          return new Promise(function (r) { canvas.toBlob(r, type, IMAGE_QUALITY); });
        };

        toBlob("image/webp").then(function (webpBlob) {
          if (webpBlob && webpBlob.type === "image/webp" && webpBlob.size < origSize) {
            resolve(new File([webpBlob], file.name.replace(/\.[^.]+$/, "") + ".webp", { type: "image/webp" }));
            return;
          }
          return toBlob("image/jpeg").then(function (jpgBlob) {
            if (jpgBlob && jpgBlob.size < origSize) {
              resolve(new File([jpgBlob], file.name.replace(/\.[^.]+$/, "") + ".jpg", { type: "image/jpeg" }));
            } else {
              resolve(file);
            }
          });
        });
      }).catch(function () { resolve(file); });
    });
  }

  function uploadMedia(file, kind) {
    if (!file) return Promise.reject(new Error("No file selected."));
    if (kind === "audio" && file.size > MAX_AUDIO_BYTES) {
      return Promise.reject(new Error(
        "This file is " + formatSize(file.size) + ". Please compress it to under 4.2 MB (128 kbps MP3 works well)."
      ));
    }
    var prep = kind === "image" ? compressImage(file) : Promise.resolve(file);
    var origSize = file.size;

    return prep.then(function (readyFile) {
      if (kind === "image" && readyFile.size > 4 * 1024 * 1024) {
        throw new Error("This image is " + formatSize(readyFile.size) + " even after compression. Please use a smaller image (under 4 MB).");
      }
      var q = "?kind=" + encodeURIComponent(kind) + "&filename=" + encodeURIComponent(readyFile.name || kind);
      return fetch("/api/admin/media" + q, {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": readyFile.type || "application/octet-stream" },
        body: readyFile,
      }).then(function (res) {
        return res.json().catch(function () { return {}; }).then(function (data) {
          if (!res.ok) throw new Error(data.error || ("Upload failed (" + res.status + ")"));
          if (state.draft) {
            state.draft.media = state.draft.media || { manifest: {} };
            state.draft.media.manifest = state.draft.media.manifest || {};
            state.draft.media.manifest[data.id] = {
              id: data.id,
              kind: kind,
              filename: data.filename,
              contentType: data.contentType,
              ext: data.ext,
              size: data.size,
              url: data.url,
            };
          }
          if (kind === "image" && readyFile.size < origSize) {
            showToast("Uploaded & compressed: " + formatSize(origSize) + " → " + formatSize(readyFile.size));
          } else {
            showToast("Uploaded (" + formatSize(readyFile.size) + ").");
          }
          return data;
        });
      });
    });
  }

  function tryDeleteDraftMedia(mediaId) {
    if (!mediaId) return;
    if (state.draft && state.draft.media && state.draft.media.manifest) {
      delete state.draft.media.manifest[mediaId];
    }
    // Best effort: server returns 409 if the file is still live until next Publish
    fetch("/api/admin/media/" + encodeURIComponent(mediaId), {
      method: "DELETE",
      credentials: "same-origin",
    }).catch(function () {});
  }

  /* ---------------------------------------------------------------------------
     Field & Widget Builders
     --------------------------------------------------------------------------- */
  function fieldText(label, val, onChange, opts) {
    opts = opts || {};
    var input = opts.multiline
      ? el("textarea", { placeholder: opts.placeholder || "", value: val == null ? "" : val, oninput: function (e) { onChange(e.target.value); markDirty(); } })
      : el("input", { type: opts.type || "text", placeholder: opts.placeholder || "", value: val == null ? "" : val, oninput: function (e) { onChange(opts.type === "number" ? Number(e.target.value) : e.target.value); markDirty(); } });
    return el("label", { class: "field" }, [
      el("span", { text: label }),
      input,
      opts.help ? el("small", { text: opts.help }) : null,
    ]);
  }

  function fieldSelect(label, val, options, onChange, help) {
    var sel = el("select", { onchange: function (e) { onChange(e.target.value); markDirty(); } });
    options.forEach(function (opt) {
      var o = typeof opt === "string" ? { value: opt, label: opt } : opt;
      var node = el("option", { value: o.value, text: o.label });
      if (String(val) === String(o.value)) node.selected = true;
      sel.appendChild(node);
    });
    return el("label", { class: "field" }, [
      el("span", { text: label }),
      sel,
      help ? el("small", { text: help }) : null,
    ]);
  }

  function fieldToggle(title, desc, checked, onChange) {
    return el("label", { class: "toggle-row" }, [
      el("div", null, [el("strong", { text: title }), desc ? el("small", { text: desc }) : null]),
      el("input", { type: "checkbox", class: "switch", checked: !!checked, onchange: function (e) { onChange(e.target.checked); markDirty(); } }),
    ]);
  }

  function paneHeader(title, subtitle) {
    return el("div", { class: "pane-header" }, [
      el("h2", { text: title }),
      subtitle ? el("p", { text: subtitle }) : null,
    ]);
  }

  function imageUploader(label, url, mediaId, onSet, onClear) {
    var thumb = el("div", { class: "media-thumb" }, [
      url ? el("img", { src: url, alt: label }) : el("span", { text: "🖼" }),
    ]);
    var status = el("div", { class: "media-meta", text: url ? "Uploaded image ready" : "No photo uploaded yet (shows neat placeholder)" });
    var fileInput = el("input", {
      type: "file",
      accept: "image/jpeg,image/png,image/webp",
      onchange: function (e) {
        var f = e.target.files && e.target.files[0];
        if (!f) return;
        status.textContent = "Compressing & uploading…";
        uploadMedia(f, "image").then(function (data) {
          if (mediaId && mediaId !== data.id) tryDeleteDraftMedia(mediaId);
          onSet(data);
          markDirty();
          renderActiveTab();
        }).catch(function (err) {
          status.textContent = err.message;
          showToast(err.message, true);
        });
      },
    });

    return el("div", { class: "field" }, [
      label ? el("span", { text: label }) : null,
      el("div", { class: "media-box" }, [
        thumb,
        el("div", { class: "media-info" }, [
          status,
          el("div", { class: "media-actions" }, [
            el("label", { class: "btn primary sm file-label" }, [
              url ? "Replace photo" : "Upload photo",
              fileInput,
            ]),
            url ? el("button", { type: "button", class: "btn danger sm", text: "Remove", onclick: function () {
              if (mediaId) tryDeleteDraftMedia(mediaId);
              onClear();
              markDirty();
              renderActiveTab();
            } }) : null,
          ]),
          el("small", { class: "media-meta", text: "Automatically resized to max 1600px WebP/JPEG to keep pages fast." }),
        ]),
      ]),
    ]);
  }

  function audioUploader(label, url, mediaId, onSet, onClear) {
    var status = el("div", { class: "media-meta", text: url ? "Uploaded audio ready" : "No audio file uploaded (uses gentle built-in melody)" });
    var fileInput = el("input", {
      type: "file",
      accept: "audio/mpeg,audio/mp3,audio/mp4,audio/x-m4a,audio/ogg,audio/wav,audio/aac,.mp3,.m4a,.ogg,.wav,.aac",
      onchange: function (e) {
        var f = e.target.files && e.target.files[0];
        if (!f) return;
        status.textContent = "Uploading audio…";
        uploadMedia(f, "audio").then(function (data) {
          if (mediaId && mediaId !== data.id) tryDeleteDraftMedia(mediaId);
          onSet(data);
          markDirty();
          renderActiveTab();
        }).catch(function (err) {
          status.textContent = err.message;
          showToast(err.message, true);
        });
      },
    });
    var preview = url ? el("audio", { class: "audio-preview", controls: true, preload: "none", src: url }) : null;
    return el("div", { class: "field" }, [
      label ? el("span", { text: label }) : null,
      el("div", { class: "media-box" }, [
        el("div", { class: "media-info", style: "width:100%" }, [
          status,
          preview,
          el("div", { class: "media-actions" }, [
            el("label", { class: "btn primary sm file-label" }, [
              url ? "Replace audio" : "Upload audio",
              fileInput,
            ]),
            url ? el("button", { type: "button", class: "btn danger sm", text: "Remove", onclick: function () {
              if (mediaId) tryDeleteDraftMedia(mediaId);
              onClear();
              markDirty();
              renderActiveTab();
            } }) : null,
          ]),
          el("small", { class: "media-meta", text: "Max 4.2 MB (MP3, M4A, OGG, WAV, or AAC). 128 kbps MP3 works best on free hosting." }),
        ]),
      ]),
    ]);
  }

  function moveItem(arr, idx, dir) {
    var next = idx + dir;
    if (next < 0 || next >= arr.length) return;
    var tmp = arr[idx];
    arr[idx] = arr[next];
    arr[next] = tmp;
    markDirty();
    renderActiveTab();
  }

  function itemControls(arr, idx, onDeleteExtra) {
    return el("div", { class: "item-controls" }, [
      el("button", { type: "button", class: "btn ghost sm", text: "↑", title: "Move up", disabled: idx === 0, onclick: function () { moveItem(arr, idx, -1); } }),
      el("button", { type: "button", class: "btn ghost sm", text: "↓", title: "Move down", disabled: idx === arr.length - 1, onclick: function () { moveItem(arr, idx, 1); } }),
      el("button", { type: "button", class: "btn danger sm", text: "Delete", onclick: function () {
        if (onDeleteExtra) onDeleteExtra(arr[idx]);
        arr.splice(idx, 1);
        markDirty();
        renderActiveTab();
      } }),
    ]);
  }

  function stringListEditor(title, arr, addLabel, placeholder) {
    var list = el("div", { class: "repeater" });
    arr.forEach(function (val, i) {
      list.appendChild(el("div", { class: "inline-row" }, [
        el("textarea", { style: "min-height:48px", placeholder: placeholder || "", value: val, oninput: function (e) { arr[i] = e.target.value; markDirty(); } }),
        el("button", { type: "button", class: "btn ghost sm", text: "↑", disabled: i === 0, onclick: function () { moveItem(arr, i, -1); } }),
        el("button", { type: "button", class: "btn ghost sm", text: "↓", disabled: i === arr.length - 1, onclick: function () { moveItem(arr, i, 1); } }),
        el("button", { type: "button", class: "btn danger sm", text: "✕", onclick: function () { arr.splice(i, 1); markDirty(); renderActiveTab(); } }),
      ]));
    });
    return el("div", { class: "panel" }, [
      el("div", { class: "panel-title" }, [
        el("span", { text: title + " (" + arr.length + ")" }),
        el("button", { type: "button", class: "btn primary sm", text: addLabel || "+ Add", onclick: function () { arr.push(""); markDirty(); renderActiveTab(); } }),
      ]),
      list,
    ]);
  }

  /* ---------------------------------------------------------------------------
     Tab Editors (all 19 content editors + Step 4/5/6 placeholders)
     --------------------------------------------------------------------------- */
  function ensureContent(key, fallback) {
    state.draft.content = state.draft.content || {};
    if (!state.draft.content[key]) state.draft.content[key] = fallback || {};
    return state.draft.content[key];
  }

  var TABS = {
    general: function () {
      var m = state.draft.meta = state.draft.meta || {};
      var g = state.draft.gate = state.draft.gate || {};
      return [
        paneHeader("General & Opening Gate", "Core name, milestone, dates, browser tab title, and the opening gift box."),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Celebration Details" }),
          el("div", { class: "grid-2" }, [
            fieldText("Greeting line", m.greeting, function (v) { m.greeting = v; }, { placeholder: "Happy Birthday," }),
            fieldText("Name / Title", m.name, function (v) { m.name = v; }, { placeholder: "Her Name" }),
            fieldText("Age / Milestone number", m.age, function (v) { m.age = v; }, { type: "number", help: "Used for cake candles, hero badge, and finale." }),
            fieldText("Browser tab title", m.title, function (v) { m.title = v; }),
          ]),
          fieldText("Meta description (optional)", m.description, function (v) { m.description = v; }),
          el("div", { class: "grid-3" }, [
            fieldText("Birth date (YYYY-MM-DD)", m.birthDate, function (v) { m.birthDate = v; }, { type: "date", help: "Powers the live age capsule." }),
            fieldText("Friendship start date", m.friendshipStartDate, function (v) { m.friendshipStartDate = v; }, { type: "date", help: "Powers the milestone counter." }),
            fieldText("Birthday date", m.birthdayDate, function (v) { m.birthdayDate = v; }, { type: "date", help: "Used if Preview Mode is off." }),
          ]),
          fieldToggle("Preview Mode", "Keep the finale unlocked even if the birthday date is in the future.", m.previewMode !== false, function (v) { m.previewMode = v; }),
        ]),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Opening Gift Gate" }),
          fieldToggle("Show opening gift box", "Visitors tap the wrapped gift box to enter the site.", g.enabled !== false, function (v) { g.enabled = v; }),
          el("div", { class: "grid-3" }, [
            fieldText("Intro line", g.lede, function (v) { g.lede = v; }),
            fieldText("Tap hint", g.hint, function (v) { g.hint = v; }),
            fieldText("Reveal line", g.readyText, function (v) { g.readyText = v; }),
          ]),
        ]),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Dock, Replay & Easter Eggs" }),
          el("div", { class: "grid-2" }, [
            fieldText("Chapters button label", m.dockTitle, function (v) { m.dockTitle = v; }),
            fieldText("Chapters close button", m.sheetClose, function (v) { m.sheetClose = v; }),
            fieldText("Replay toast message", m.replayToast, function (v) { m.replayToast = v; }),
            fieldText("All eggs found toast", m.eggFoundToast, function (v) { m.eggFoundToast = v; }),
          ]),
          fieldText("Bonus egg toast (optional)", m.eggBonusToast, function (v) { m.eggBonusToast = v; }),
        ]),
      ];
    },

    hero: function () {
      var h = ensureContent("hero");
      return [
        paneHeader("Hero & Portrait", "The opening screen right after the gift box."),
        el("div", { class: "panel" }, [
          imageUploader("Hero portrait photo", h.photo, h.photoMediaId, function (data) { h.photo = data.url; h.photoMediaId = data.id; }, function () { h.photo = null; h.photoMediaId = null; }),
          el("div", { class: "grid-2" }, [
            fieldText("Photo alt text (accessibility)", h.photoAlt, function (v) { h.photoAlt = v; }),
            fieldText("Polaroid caption", h.photoCaption, function (v) { h.photoCaption = v; }),
            fieldText("Top handwritten note", h.note, function (v) { h.note = v; }),
            fieldText("Milestone badge label", h.milestoneLabel, function (v) { h.milestoneLabel = v; }),
          ]),
          fieldText("Handwritten heading below photo", h.handLine, function (v) { h.handLine = v; }),
          fieldText("Short description", h.lede, function (v) { h.lede = v; }, { multiline: true }),
          el("div", { class: "grid-2" }, [
            fieldText("Whisper line", h.whisper, function (v) { h.whisper = v; }),
            fieldText("Scroll prompt", h.scrollText, function (v) { h.scrollText = v; }),
          ]),
        ]),
      ];
    },

    cake: function () {
      var c = ensureContent("cake");
      return [
        paneHeader("Birthday Cake", "Interactive candles automatically match the age set in General."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", c.eyebrow, function (v) { c.eyebrow = v; }),
            fieldText("Heading", c.heading, function (v) { c.heading = v; }),
            fieldText("Singular label (1 candle)", c.candleWordSingular, function (v) { c.candleWordSingular = v; }),
            fieldText("Plural label (2+ candles)", c.candleWordPlural, function (v) { c.candleWordPlural = v; }),
          ]),
          fieldText("Description", c.lede, function (v) { c.lede = v; }),
          fieldText("Message after blowing out", c.doneMessage, function (v) { c.doneMessage = v; }),
          fieldText("Toast popup after blowing out", c.doneToast, function (v) { c.doneToast = v; }),
        ]),
      ];
    },

    gallery: function () {
      var gl = ensureContent("gallery");
      gl.photos = Array.isArray(gl.photos) ? gl.photos : [];
      var cards = el("div", { class: "repeater" });
      gl.photos.forEach(function (p, i) {
        cards.appendChild(el("div", { class: "item-card" }, [
          el("div", { class: "item-card-head" }, [
            el("strong", { text: "Photo " + (i + 1) + (p.title ? " — " + p.title : "") }),
            itemControls(gl.photos, i, function (removed) { if (removed.mediaId) tryDeleteDraftMedia(removed.mediaId); }),
          ]),
          imageUploader("Image", p.src, p.mediaId, function (data) { p.src = data.url; p.mediaId = data.id; }, function () { p.src = ""; p.mediaId = null; }),
          el("div", { class: "grid-2" }, [
            fieldText("Title", p.title, function (v) { p.title = v; }),
            fieldText("Caption", p.caption, function (v) { p.caption = v; }),
            fieldText("Taped sticky note", p.note, function (v) { p.note = v; }),
            fieldText("Alt text", p.alt, function (v) { p.alt = v; }),
          ]),
          fieldSelect("Photo focal point", p.focal || "center center", [
            "center center", "top center", "bottom center", "left center", "right center",
            "top left", "top right", "bottom left", "bottom right",
          ], function (v) { p.focal = v; }, "Controls which part stays visible when cropped."),
        ]));
      });
      return [
        paneHeader("Photo Gallery", "Upload, reorder, caption, and add taped sticky notes to each Polaroid."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", gl.eyebrow, function (v) { gl.eyebrow = v; }),
            fieldText("Heading", gl.heading, function (v) { gl.heading = v; }),
            fieldText("Whisper line", gl.whisper, function (v) { gl.whisper = v; }),
            fieldText("Swipe hint", gl.hint, function (v) { gl.hint = v; }),
          ]),
        ]),
        el("div", { class: "panel" }, [
          el("div", { class: "panel-title" }, [
            el("span", { text: "Photos (" + gl.photos.length + ")" }),
            el("button", { type: "button", class: "btn primary sm", text: "+ Add photo", onclick: function () {
              gl.photos.push({ mediaId: null, src: "", fallback: "", title: "", caption: "", note: "", focal: "center center", alt: "" });
              markDirty(); renderActiveTab();
            } }),
          ]),
          cards,
        ]),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Empty \"Future Memory\" Card" }),
          el("div", { class: "grid-2" }, [
            fieldText("Card title", gl.emptyCardTitle, function (v) { gl.emptyCardTitle = v; }),
            fieldText("Card text", gl.emptyCardText, function (v) { gl.emptyCardText = v; }),
            fieldText("Bottom line", gl.emptyCardCta, function (v) { gl.emptyCardCta = v; }),
            fieldText("Tap toast", gl.emptyCardToast, function (v) { gl.emptyCardToast = v; }),
          ]),
        ]),
      ];
    },

    roseMemory: function () {
      var rm = ensureContent("roseMemory");
      rm.cards = Array.isArray(rm.cards) ? rm.cards : [];
      var list = el("div", { class: "repeater" });
      rm.cards.forEach(function (c, i) {
        list.appendChild(el("div", { class: "item-card" }, [
          el("div", { class: "item-card-head" }, [
            el("strong", { text: "Keepsake Card " + (i + 1) }),
            itemControls(rm.cards, i, function (rem) { if (rem.mediaId) tryDeleteDraftMedia(rem.mediaId); }),
          ]),
          imageUploader("Keepsake image", c.src, c.mediaId, function (data) { c.src = data.url; c.mediaId = data.id; }, function () { c.src = ""; c.mediaId = null; }),
          el("div", { class: "grid-2" }, [
            fieldText("Tag pill (optional)", c.tag, function (v) { c.tag = v; }),
            fieldText("Alt text", c.alt, function (v) { c.alt = v; }),
          ]),
          fieldText("Caption note", c.caption, function (v) { c.caption = v; }, { multiline: true }),
        ]));
      });
      return [
        paneHeader("Keepsake Cards", "The floating photo keepsakes section (replaces the old hardcoded rose & heart files)."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", rm.eyebrow, function (v) { rm.eyebrow = v; }),
            fieldText("Heading", rm.heading, function (v) { rm.heading = v; }),
          ]),
          fieldText("Description", rm.lede, function (v) { rm.lede = v; }),
          fieldText("Whisper line", rm.whisper, function (v) { rm.whisper = v; }),
        ]),
        el("div", { class: "panel" }, [
          el("div", { class: "panel-title" }, [
            el("span", { text: "Cards (" + rm.cards.length + ")" }),
            el("button", { type: "button", class: "btn primary sm", text: "+ Add card", onclick: function () {
              rm.cards.push({ mediaId: null, src: "", alt: "", tag: "", caption: "" });
              markDirty(); renderActiveTab();
            } }),
          ]),
          list,
        ]),
      ];
    },

    story: function () {
      var st = ensureContent("story");
      st.memories = Array.isArray(st.memories) ? st.memories : [];
      var list = el("div", { class: "repeater" });
      st.memories.forEach(function (m, i) {
        list.appendChild(el("div", { class: "item-card" }, [
          el("div", { class: "item-card-head" }, [
            el("strong", { text: "Memory " + (i + 1) + (m.title ? " — " + m.title : "") }),
            itemControls(st.memories, i),
          ]),
          el("div", { class: "grid-2" }, [
            fieldText("Title", m.title, function (v) { m.title = v; }),
            fieldText("Date label (optional)", m.date, function (v) { m.date = v; }),
          ]),
          fieldText("Story text", m.text, function (v) { m.text = v; }, { multiline: true }),
          fieldText("Sticky note", m.note, function (v) { m.note = v; }),
        ]));
      });
      return [
        paneHeader("Story Timeline", "Scrapbook memories shown in order (and randomly drawn by the Memory Capsule)."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", st.eyebrow, function (v) { st.eyebrow = v; }),
            fieldText("Heading", st.heading, function (v) { st.heading = v; }),
            fieldText("Description", st.lede, function (v) { st.lede = v; }),
            fieldText("Whisper line", st.whisper, function (v) { st.whisper = v; }),
          ]),
          fieldText("Empty list message", st.emptyText, function (v) { st.emptyText = v; }),
        ]),
        el("div", { class: "panel" }, [
          el("div", { class: "panel-title" }, [
            el("span", { text: "Memories (" + st.memories.length + ")" }),
            el("button", { type: "button", class: "btn primary sm", text: "+ Add memory", onclick: function () {
              st.memories.push({ title: "", text: "", note: "", date: "" });
              markDirty(); renderActiveTab();
            } }),
          ]),
          list,
        ]),
      ];
    },

    reasons: function () {
      var rs = ensureContent("reasons");
      rs.items = Array.isArray(rs.items) ? rs.items : [];
      var layouts = [];
      for (var li = 1; li <= 22; li++) layouts.push("l" + (li < 10 ? "0" : "") + li);
      var motions = ["rise", "fall", "float", "burst", "wave", "pulse", "orbit", "twinkle", "drift", "spiral"];
      var shapes = ["petal", "round", "heart", "star", "glow", "diamond", "ring", "ribbon", "bolt"];

      var list = el("div", { class: "repeater" });
      rs.items.forEach(function (r, i) {
        list.appendChild(el("div", { class: "item-card" }, [
          el("div", { class: "item-card-head" }, [
            el("strong", { text: "Reason #" + (i + 1) + (r.t ? " — " + r.t : "") }),
            itemControls(rs.items, i),
          ]),
          el("div", { class: "grid-3" }, [
            fieldText("Badge / Emoji / #", r.g, function (v) { r.g = v; }),
            fieldText("Title", r.t, function (v) { r.t = v; }),
            fieldText("Small tag", r.tag, function (v) { r.tag = v; }),
          ]),
          fieldText("Message", r.x, function (v) { r.x = v; }, { multiline: true }),
          el("div", { class: "grid-3" }, [
            fieldSelect("Layout", r.l || layouts[i % 22], layouts, function (v) { r.l = v; }),
            fieldSelect("Motion", r.mo || "float", motions, function (v) { r.mo = v; }),
            fieldSelect("Particle shape", r.s || "petal", shapes, function (v) { r.s = v; }),
          ]),
          el("div", { class: "grid-2" }, [
            el("label", { class: "field" }, [
              el("span", { text: "Accent color" }),
              el("div", { class: "inline-row" }, [
                el("input", { type: "color", value: /^#[0-9a-f]{6}$/i.test(r.a || "") ? r.a : "#F7B6C8", oninput: function (e) { r.a = e.target.value; markDirty(); } }),
                el("input", { type: "text", value: r.a || "#F7B6C8", oninput: function (e) { r.a = e.target.value; markDirty(); } }),
              ]),
            ]),
            fieldText("Particle count", r.c || 12, function (v) { r.c = Math.max(0, Math.min(24, Number(v) || 12)); }, { type: "number" }),
          ]),
        ]));
      });

      return [
        paneHeader("Reasons (" + rs.items.length + ")", "Add any number of reasons — not locked to 22! Use {count} to keep headings accurate automatically."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Intro eyebrow", rs.eyebrow, function (v) { rs.eyebrow = v; }, { help: "Supports {count}, {name}, {age}, {ordinalAge}" }),
            fieldText("Intro heading", rs.heading, function (v) { rs.heading = v; }),
            fieldText("Intro whisper", rs.whisper, function (v) { rs.whisper = v; }),
            fieldText("Intro handwritten line", rs.hand, function (v) { rs.hand = v; }),
            fieldText("Start button", rs.startButton, function (v) { rs.startButton = v; }),
            fieldText("Sticky bar title", rs.barTitle, function (v) { rs.barTitle = v; }),
            fieldText("Next cue", rs.nextCue, function (v) { rs.nextCue = v; }),
            fieldText("Last card cue", rs.lastCue, function (v) { rs.lastCue = v; }),
          ]),
          fieldText("Last card dedication", rs.dedication, function (v) { rs.dedication = v; }),
        ]),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Climax Popup Card" }),
          el("div", { class: "grid-2" }, [
            fieldText("Top handwritten line", rs.climaxTop, function (v) { rs.climaxTop = v; }),
            fieldText("Subtitle", rs.climaxSub, function (v) { rs.climaxSub = v; }),
            fieldText("Title", rs.climaxTitle, function (v) { rs.climaxTitle = v; }),
            fieldText("Continue button", rs.climaxButton, function (v) { rs.climaxButton = v; }),
          ]),
        ]),
        el("div", { class: "panel" }, [
          el("div", { class: "panel-title" }, [
            el("span", { text: "Reason Cards (" + rs.items.length + ")" }),
            el("button", { type: "button", class: "btn primary sm", text: "+ Add reason", onclick: function () {
              var n = rs.items.length;
              rs.items.push({ g: String(n + 1).padStart(2, "0"), t: "", x: "", tag: "", a: "#F7B6C8", l: layouts[n % 22], mo: motions[n % motions.length], s: shapes[n % shapes.length], c: 12 });
              markDirty(); renderActiveTab();
            } }),
          ]),
          list,
        ]),
      ];
    },

    sky: function () {
      var sk = ensureContent("sky");
      sk.wishes = Array.isArray(sk.wishes) ? sk.wishes : [];
      return [
        paneHeader("Wishing Sky", "Interactive moon & shooting stars revealing a wish each time you tap."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", sk.eyebrow, function (v) { sk.eyebrow = v; }, { help: "Supports {count}" }),
            fieldText("Heading", sk.heading, function (v) { sk.heading = v; }),
            fieldText("Subtitle", sk.sub, function (v) { sk.sub = v; }),
            fieldText("Orb label", sk.orbLabel, function (v) { sk.orbLabel = v; }),
            fieldText("Button label", sk.buttonText, function (v) { sk.buttonText = v; }),
            fieldText("Initial wish text", sk.idleText, function (v) { sk.idleText = v; }),
            fieldText("Counter (1 wish)", sk.countSingular, function (v) { sk.countSingular = v; }),
            fieldText("Counter (2+ wishes)", sk.countPlural, function (v) { sk.countPlural = v; }),
            fieldText("Milestone at 5 wishes", sk.milestone5, function (v) { sk.milestone5 = v; }),
            fieldText("Milestone at 10 wishes", sk.milestone10, function (v) { sk.milestone10 = v; }),
          ]),
          el("div", { class: "grid-3" }, [
            fieldText("Secret wish trigger #", sk.secretTrigger || 7, function (v) { sk.secretTrigger = Number(v) || 7; }, { type: "number" }),
            fieldText("Secret wish lead-in", sk.secretLead, function (v) { sk.secretLead = v; }),
            fieldText("Secret wish reveal", sk.secretText, function (v) { sk.secretText = v; }),
          ]),
          el("div", { class: "grid-2" }, [
            fieldText("Emotional note line 1", sk.emotionalNoteLine1, function (v) { sk.emotionalNoteLine1 = v; }),
            fieldText("Emotional note line 2", sk.emotionalNoteLine2, function (v) { sk.emotionalNoteLine2 = v; }),
          ]),
        ]),
        stringListEditor("Wishes", sk.wishes, "+ Add wish", "Write a wish…"),
      ];
    },

    capsule: function () {
      var cp = ensureContent("capsule");
      cp.tags = Array.isArray(cp.tags) ? cp.tags : [];
      return [
        paneHeader("Memory Capsule", "Pulls a random entry from your Story Timeline each time it's tapped."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", cp.eyebrow, function (v) { cp.eyebrow = v; }),
            fieldText("Heading", cp.heading, function (v) { cp.heading = v; }),
            fieldText("Initial note", cp.note, function (v) { cp.note = v; }),
            fieldText("Opened note", cp.openedNote, function (v) { cp.openedNote = v; }),
            fieldText("Vault title", cp.vaultTitle, function (v) { cp.vaultTitle = v; }),
            fieldText("Vault text", cp.vaultText, function (v) { cp.vaultText = v; }),
            fieldText("Button label", cp.buttonText, function (v) { cp.buttonText = v; }),
            fieldText("Empty toast", cp.emptyToast, function (v) { cp.emptyToast = v; }),
          ]),
        ]),
        stringListEditor("Random Tags", cp.tags, "+ Add tag", "e.g. classic"),
      ];
    },

    unsaid: function () {
      var un = ensureContent("unsaid");
      un.items = Array.isArray(un.items) ? un.items : [];
      var list = el("div", { class: "repeater" });
      un.items.forEach(function (it, i) {
        list.appendChild(el("div", { class: "item-card" }, [
          el("div", { class: "item-card-head" }, [el("strong", { text: "Line " + (i + 1) }), itemControls(un.items, i)]),
          fieldText("Main line", it.line, function (v) { it.line = v; }, { multiline: true }),
          fieldText("Handwritten note underneath", it.note, function (v) { it.note = v; }),
        ]));
      });
      return [
        paneHeader("Things I Never Say Enough", "Slow, quiet quotes cycling on screen with handwritten notes."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", un.eyebrow, function (v) { un.eyebrow = v; }),
            fieldText("Next button label", un.nextText, function (v) { un.nextText = v; }),
          ]),
        ]),
        el("div", { class: "panel" }, [
          el("div", { class: "panel-title" }, [
            el("span", { text: "Lines (" + un.items.length + ")" }),
            el("button", { type: "button", class: "btn primary sm", text: "+ Add line", onclick: function () { un.items.push({ line: "", note: "" }); markDirty(); renderActiveTab(); } }),
          ]),
          list,
        ]),
      ];
    },

    counter: function () {
      var ct = ensureContent("counter");
      return [
        paneHeader("Milestone Counter", "Counts up from the Friendship Start Date set in General & Gate."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", ct.eyebrow, function (v) { ct.eyebrow = v; }),
            fieldText("Heading", ct.heading, function (v) { ct.heading = v; }),
            fieldText("Subtitle", ct.sub, function (v) { ct.sub = v; }),
            fieldText("Date label text", ct.exactDateLabel, function (v) { ct.exactDateLabel = v; }),
          ]),
          fieldText("Shown when no date is set", ct.emptyText, function (v) { ct.emptyText = v; }),
          fieldText("Note heading", ct.noteHeading, function (v) { ct.noteHeading = v; }),
          fieldText("Note body", ct.noteBody, function (v) { ct.noteBody = v; }, { multiline: true }),
          el("div", { class: "grid-2" }, [
            fieldText("Note closing line", ct.noteStill, function (v) { ct.noteStill = v; }),
            fieldText("Bottom summary line", ct.footerLine, function (v) { ct.footerLine = v; }),
          ]),
        ]),
      ];
    },

    voice: function () {
      var vn = ensureContent("voice");
      vn.card = vn.card || {};
      vn.card.paragraphs = Array.isArray(vn.card.paragraphs) ? vn.card.paragraphs : [];
      var au = state.draft.audio = state.draft.audio || {};
      au.voiceNote = au.voiceNote || { mediaId: null, url: "", title: "" };
      return [
        paneHeader("Voice Note", "Upload a personal audio note (≤ 4.5 MB). When empty, visitors see a neat card with the handwritten message."),
        el("div", { class: "panel" }, [
          audioUploader("Voice note audio", au.voiceNote.url, au.voiceNote.mediaId,
            function (data) { au.voiceNote.url = data.url; au.voiceNote.mediaId = data.id; },
            function () { au.voiceNote.url = ""; au.voiceNote.mediaId = null; }
          ),
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", vn.eyebrow, function (v) { vn.eyebrow = v; }),
            fieldText("Heading", vn.heading, function (v) { vn.heading = v; }),
            fieldText("Subtitle", vn.subtitle, function (v) { vn.subtitle = v; }),
            fieldText("Instruction below player", vn.instruction, function (v) { vn.instruction = v; }),
            fieldText("Idle status", vn.idleStatus, function (v) { vn.idleStatus = v; }),
            fieldText("Playing status", vn.playingStatus, function (v) { vn.playingStatus = v; }),
            fieldText("Paused status", vn.pausedStatus, function (v) { vn.pausedStatus = v; }),
            fieldText("Ended status", vn.endedStatus, function (v) { vn.endedStatus = v; }),
            fieldText("Empty card title", vn.sealedTitle, function (v) { vn.sealedTitle = v; }),
            fieldText("Empty card subtitle", vn.sealedSub, function (v) { vn.sealedSub = v; }),
            fieldText("Empty card button", vn.sealedBtn, function (v) { vn.sealedBtn = v; }),
            fieldText("Send heart button", vn.heartBtn, function (v) { vn.heartBtn = v; }),
          ]),
          fieldText("Heart button toast", vn.heartToast, function (v) { vn.heartToast = v; }),
        ]),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Handwritten Appreciation Card" }),
          el("div", { class: "grid-2" }, [
            fieldText("Stamp label", vn.card.stamp, function (v) { vn.card.stamp = v; }),
            fieldText("Card title", vn.card.title, function (v) { vn.card.title = v; }),
            fieldText("Card subtitle", vn.card.subtitle, function (v) { vn.card.subtitle = v; }),
            fieldText("Salutation", vn.card.salutation, function (v) { vn.card.salutation = v; }),
            fieldText("Core box text", vn.card.coreText, function (v) { vn.card.coreText = v; }),
            fieldText("Highlight line", vn.card.highlightLine, function (v) { vn.card.highlightLine = v; }),
            fieldText("Closing line", vn.card.closing, function (v) { vn.card.closing = v; }),
            fieldText("Signature", vn.card.signature, function (v) { vn.card.signature = v; }),
          ]),
        ]),
        stringListEditor("Card Paragraphs", vn.card.paragraphs, "+ Add paragraph"),
      ];
    },

    music: function () {
      var au = state.draft.audio = state.draft.audio || {};
      au.tracks = au.tracks || {};
      var defs = [
        { key: "welcome", label: "Welcome (Gate, Hero, Cake)", motif: "gentleGarden" },
        { key: "reasons", label: "Gallery, Keepsakes, Story, Reasons & Sky", motif: "softPiano" },
        { key: "letter", label: "Capsule, Unsaid, Voice, Letter & Gift", motif: "emotionalPiano" },
        { key: "finale", label: "Grand Finale", motif: "warmFinale" },
      ];
      var motifs = ["gentleGarden", "softPiano", "emotionalPiano", "warmFinale", "placeholderTwo"];
      return [
        paneHeader("Section Music", "Upload custom MP3/M4A/OGG tracks per mood (≤ 4.5 MB each). Leaving a slot empty uses the soft built-in piano chime."),
      ].concat(defs.map(function (d) {
        var tr = au.tracks[d.key] = au.tracks[d.key] || { mediaId: null, url: "", title: d.key, sub: "", targetVol: 0.2, motif: d.motif };
        return el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: d.label }),
          audioUploader("Track audio", tr.url, tr.mediaId,
            function (data) { tr.url = data.url; tr.mediaId = data.id; },
            function () { tr.url = ""; tr.mediaId = null; }
          ),
          el("div", { class: "grid-2" }, [
            fieldText("Track title (shown in dock)", tr.title, function (v) { tr.title = v; }),
            fieldText("Subtitle", tr.sub, function (v) { tr.sub = v; }),
            fieldText("Target volume (0.0 – 1.0)", tr.targetVol != null ? tr.targetVol : 0.2, function (v) { tr.targetVol = Math.max(0, Math.min(1, Number(v) || 0.2)); }, { type: "number" }),
            fieldSelect("Built-in synth fallback", tr.motif || d.motif, motifs, function (v) { tr.motif = v; }),
          ]),
        ]);
      }));
    },

    letter: function () {
      var lt = ensureContent("letter");
      lt.body = Array.isArray(lt.body) ? lt.body : [];
      lt.highlights = Array.isArray(lt.highlights) ? lt.highlights : [];
      return [
        paneHeader("3D Envelope & Letter", "Supports {name}, {age}, {ordinalAge}, and {count}."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", lt.eyebrow, function (v) { lt.eyebrow = v; }),
            fieldText("Heading", lt.heading, function (v) { lt.heading = v; }),
            fieldText("Whisper line", lt.whisper, function (v) { lt.whisper = v; }),
            fieldText("Envelope address", lt.envelopeAddress, function (v) { lt.envelopeAddress = v; }),
            fieldText("Tap hint", lt.hint, function (v) { lt.hint = v; }),
            fieldText("Tap cue", lt.hintCue, function (v) { lt.hintCue = v; }),
            fieldText("Letter badge", lt.badge, function (v) { lt.badge = v; }),
            fieldText("Stamp text", lt.stamp, function (v) { lt.stamp = v; }),
            fieldText("Greeting (Dear…)", lt.dear, function (v) { lt.dear = v; }),
            fieldText("Sign-off", lt.sig, function (v) { lt.sig = v; }),
          ]),
          fieldText("Signature / PS note", lt.note, function (v) { lt.note = v; }),
        ]),
        stringListEditor("Letter Paragraphs", lt.body, "+ Add paragraph"),
        stringListEditor("Highlighted Phrases (optional)", lt.highlights, "+ Add phrase", "Exact phrase inside a paragraph to highlight"),
      ];
    },

    scratch: function () {
      var sc = ensureContent("scratch");
      return [
        paneHeader("Scratch Card", "Foil card visitors rub open to reveal a gift or promise."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", sc.eyebrow, function (v) { sc.eyebrow = v; }),
            fieldText("Heading", sc.heading, function (v) { sc.heading = v; }),
            fieldText("Foil text", sc.foilText, function (v) { sc.foilText = v; }),
            fieldText("Scratch hint", sc.hint, function (v) { sc.hint = v; }),
            fieldText("Revealed prize title", sc.title, function (v) { sc.title = v; }),
            fieldText("Revealed subtitle", sc.sub, function (v) { sc.sub = v; }),
            fieldText("Status after reveal", sc.revealedStat, function (v) { sc.revealedStat = v; }),
            fieldText("Toast after reveal", sc.revealedToast, function (v) { sc.revealedToast = v; }),
          ]),
        ]),
      ];
    },

    secret: function () {
      var sr = ensureContent("secret");
      return [
        paneHeader("Press & Hold Secret", "Hidden message revealed after holding the button."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", sr.eyebrow, function (v) { sr.eyebrow = v; }),
            fieldText("Heading", sr.heading, function (v) { sr.heading = v; }),
            fieldText("Hint text", sr.hint, function (v) { sr.hint = v; }),
            fieldText("Hold duration (ms)", sr.holdMs || 1400, function (v) { sr.holdMs = Math.max(300, Number(v) || 1400); }, { type: "number" }),
          ]),
          fieldText("Secret message", sr.message, function (v) { sr.message = v; }, { multiline: true, help: "Line breaks are preserved safely." }),
          fieldText("Toast popup", sr.toast, function (v) { sr.toast = v; }),
        ]),
      ];
    },

    countdown: function () {
      var cd = ensureContent("countdown");
      return [
        paneHeader("Live Age Time Capsule", "Automatically ticks from the Birth Date set in General & Gate."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Top badge", cd.badge, function (v) { cd.badge = v; }),
            fieldText("Heading", cd.heading, function (v) { cd.heading = v; }),
            fieldText("Subtitle", cd.subtitle, function (v) { cd.subtitle = v; }),
            fieldText("Years card tag", cd.heroTag, function (v) { cd.heroTag = v; }),
            fieldText("Handwritten side note", cd.heroNote, function (v) { cd.heroNote = v; }),
            fieldText("Timeline start label", cd.startDateLabel, function (v) { cd.startDateLabel = v; }),
            fieldText("Timeline start description", cd.startDesc, function (v) { cd.startDesc = v; }),
            fieldText("Timeline end label", cd.endDateLabel, function (v) { cd.endDateLabel = v; }),
            fieldText("Timeline end description", cd.endDesc, function (v) { cd.endDesc = v; }),
            fieldText("Days alive badge", cd.daysBadge, function (v) { cd.daysBadge = v; }),
            fieldText("Days alive label", cd.daysLabel, function (v) { cd.daysLabel = v; }),
            fieldText("Days alive subtext", cd.daysSub, function (v) { cd.daysSub = v; }),
            fieldText("Born line", cd.bornLabel, function (v) { cd.bornLabel = v; }),
            fieldText("Message when birth date is empty", cd.emptyApproxText, function (v) { cd.emptyApproxText = v; }),
            fieldText("Footer message", cd.footerMsg, function (v) { cd.footerMsg = v; }),
            fieldText("Footer handwritten line", cd.footerNote, function (v) { cd.footerNote = v; }),
          ]),
        ]),
      ];
    },

    gift: function () {
      var gf = ensureContent("gift");
      gf.revealedParagraphs = Array.isArray(gf.revealedParagraphs) ? gf.revealedParagraphs : [];
      return [
        paneHeader("Date-Locked Gift Box", "Visitors must enter the exact unlock date you choose below to open the gift."),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Locked State" }),
          fieldText("Unlock date (exact match required)", gf.unlockDate, function (v) { gf.unlockDate = v; }, { type: "date", help: "Leave blank to keep the gift locked with the unset hint." }),
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", gf.eyebrow, function (v) { gf.eyebrow = v; }),
            fieldText("Heading", gf.heading, function (v) { gf.heading = v; }),
            fieldText("Subheading", gf.subhead, function (v) { gf.subhead = v; }),
            fieldText("Prompt", gf.prompt, function (v) { gf.prompt = v; }),
            fieldText("Button label", gf.unlockButton, function (v) { gf.unlockButton = v; }),
            fieldText("Wrong date hint", gf.wrongHint, function (v) { gf.wrongHint = v; }),
          ]),
          fieldText("Hint when no date is set", gf.unsetHint, function (v) { gf.unsetHint = v; }),
        ]),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Revealed Gift Message" }),
          el("div", { class: "grid-2" }, [
            fieldText("Eyebrow", gf.revealedEyebrow, function (v) { gf.revealedEyebrow = v; }),
            fieldText("Title", gf.revealedTitle, function (v) { gf.revealedTitle = v; }),
            fieldText("Climax sentence", gf.revealedClimax, function (v) { gf.revealedClimax = v; }),
            fieldText("Sign-off", gf.revealedSignoff, function (v) { gf.revealedSignoff = v; }),
          ]),
        ]),
        stringListEditor("Gift Letter Paragraphs", gf.revealedParagraphs, "+ Add paragraph"),
      ];
    },

    finale: function () {
      var fn = ensureContent("finale");
      return [
        paneHeader("Grand Finale", "Final fireworks screen and replay button."),
        el("div", { class: "panel" }, [
          el("div", { class: "grid-2" }, [
            fieldText("Big heading", fn.big, function (v) { fn.big = v; }),
            fieldText("Middle line template", fn.midTemplate, function (v) { fn.midTemplate = v; }, { help: "Supports {ordinalAge}, {age}, {name}" }),
            fieldText("Handwritten line 1", fn.hand1, function (v) { fn.hand1 = v; }),
            fieldText("Handwritten line 2", fn.hand2, function (v) { fn.hand2 = v; }),
            fieldText("Replay button", fn.replayButton, function (v) { fn.replayButton = v; }),
            fieldText("Before-midnight heading", fn.lockedBig, function (v) { fn.lockedBig = v; }),
            fieldText("Before-midnight subtext", fn.lockedMid, function (v) { fn.lockedMid = v; }),
            fieldText("Before-midnight note", fn.lockedHand, function (v) { fn.lockedHand = v; }),
          ]),
        ]),
      ];
    },

    sections: function () {
      var SECTION_NAMES = {
        hero: "🎀 Hero & Portrait",
        cake: "🎂 Birthday Cake",
        gallery: "📸 Photo Gallery",
        roseMemory: "🌹 Keepsake Cards",
        story: "📖 Story Timeline",
        reasons: "💗 Reasons",
        sky: "🌙 Wishing Sky",
        capsule: "🎁 Memory Capsule",
        unsaid: "🦋 Unsaid Lines",
        counter: "⏳ Milestone Counter",
        voice: "🎙 Voice Note",
        letter: "💌 3D Letter",
        scratch: "🪄 Scratch Card",
        secret: "🤫 Secret Hold",
        countdown: "🕒 Live Age Capsule",
        gift: "🎀 Locked Gift",
        finale: "🎆 Finale",
      };
      var DEFAULT_SECTIONS = [
        { id: "hero", label: "the beginning", visible: true },
        { id: "cake", label: "make a wish", visible: true },
        { id: "gallery", label: "our photos", visible: true },
        { id: "roseMemory", label: "a little memory", visible: true },
        { id: "story", label: "our story", visible: true },
        { id: "reasons", label: "{count} reasons", visible: true },
        { id: "sky", label: "wishing sky", visible: true },
        { id: "capsule", label: "little memories", visible: true },
        { id: "unsaid", label: "what I don't say", visible: true },
        { id: "counter", label: "how long we've got", visible: true },
        { id: "voice", label: "your voice", visible: true },
        { id: "letter", label: "the letter", visible: true },
        { id: "scratch", label: "scratch card", visible: true },
        { id: "secret", label: "don't press this", visible: true },
        { id: "countdown", label: "how long you've been here", visible: true },
        { id: "gift", label: "a little gift", visible: true },
        { id: "finale", label: "the very end", visible: true },
      ];

      var secs = Array.isArray(state.draft.sections) ? state.draft.sections : [];
      if (!secs.length) {
        secs = state.draft.sections = DEFAULT_SECTIONS.map(function (s) { return Object.assign({}, s); });
      }
      var g = state.draft.gate = state.draft.gate || { enabled: true };
      var reasonsCount = (((state.draft.content || {}).reasons || {}).items || []).length;

      // Update sidebar nav group label cleanly
      var dragFrom = -1;
      var visibleIdx = 0;
      var visibleTotal = secs.filter(function (s) { return s.visible !== false; }).length;

      var list = el("div", { class: "sec-list" });
      secs.forEach(function (sec, i) {
        var isVisible = sec.visible !== false;
        if (isVisible) visibleIdx++;
        var numText = isVisible ? String(visibleIdx).padStart(2, "0") : "OFF";

        var row = el("div", {
          class: "sec-row" + (isVisible ? "" : " is-hidden"),
          draggable: "true",
          "data-sec-id": sec.id,
          "data-sec-idx": String(i),
        });

        row.addEventListener("dragstart", function (e) {
          dragFrom = i;
          row.classList.add("dragging");
          if (e.dataTransfer) {
            e.dataTransfer.effectAllowed = "move";
            try { e.dataTransfer.setData("text/plain", String(i)); } catch (err) {}
          }
        });
        row.addEventListener("dragend", function () {
          dragFrom = -1;
          $$(".sec-row", list).forEach(function (r) { r.classList.remove("dragging", "drag-over"); });
        });
        row.addEventListener("dragover", function (e) {
          e.preventDefault();
          if (dragFrom !== -1 && dragFrom !== i) {
            $$(".sec-row", list).forEach(function (r) { r.classList.remove("drag-over"); });
            row.classList.add("drag-over");
          }
        });
        row.addEventListener("drop", function (e) {
          e.preventDefault();
          var from = dragFrom;
          if (from === -1 && e.dataTransfer) {
            var parsed = parseInt(e.dataTransfer.getData("text/plain"), 10);
            if (!isNaN(parsed)) from = parsed;
          }
          if (from === -1 || from === i || from < 0 || from >= secs.length) return;
          var moved = secs.splice(from, 1)[0];
          secs.splice(i, 0, moved);
          markDirty();
          renderActiveTab();
        });

        var handle = el("span", { class: "drag-handle", title: "Drag to reorder", "aria-hidden": "true", text: "⋮⋮" });
        var numBadge = el("span", { class: "sec-num" + (isVisible ? "" : " off"), text: numText });

        var labelPreview = String(sec.label || "").replace(/\{count\}/g, String(reasonsCount));
        var nameEl = el("div", { class: "sec-name", text: (SECTION_NAMES[sec.id] || sec.id) + (sec.id === "reasons" ? "  (shows as: " + labelPreview + ")" : "") });
        var labelInput = el("input", {
          type: "text",
          class: "sec-label-input",
          value: sec.label || "",
          placeholder: "Dock chapter label",
          "aria-label": "Dock chapter label for " + sec.id,
          oninput: function (e) {
            sec.label = e.target.value;
            markDirty();
            if (sec.id === "reasons") {
              nameEl.textContent = (SECTION_NAMES[sec.id] || sec.id) + "  (shows as: " + sec.label.replace(/\{count\}/g, String(reasonsCount)) + ")";
            }
          },
        });

        var visToggle = el("button", {
          type: "button",
          class: "btn sm " + (isVisible ? "ghost" : "primary"),
          text: isVisible ? "Hide" : "Show",
          "aria-label": (isVisible ? "Hide " : "Show ") + sec.id,
          onclick: function () {
            if (isVisible && visibleTotal <= 1) {
              showToast("Keep at least one section visible.", true);
              return;
            }
            sec.visible = !isVisible;
            markDirty();
            renderActiveTab();
          },
        });

        var upBtn = el("button", {
          type: "button",
          class: "btn ghost sm",
          text: "↑",
          title: "Move up",
          "aria-label": "Move " + sec.id + " up",
          disabled: i === 0,
          onclick: function () { moveItem(secs, i, -1); },
        });
        var downBtn = el("button", {
          type: "button",
          class: "btn ghost sm",
          text: "↓",
          title: "Move down",
          "aria-label": "Move " + sec.id + " down",
          disabled: i === secs.length - 1,
          onclick: function () { moveItem(secs, i, 1); },
        });

        row.appendChild(handle);
        row.appendChild(numBadge);
        row.appendChild(el("div", { class: "sec-body" }, [nameEl, labelInput]));
        row.appendChild(el("div", { class: "sec-actions" }, [upBtn, downBtn, visToggle]));
        list.appendChild(row);
      });

      var pinnedGate = el("div", { class: "sec-row pinned" }, [
        el("span", { class: "sec-num", text: "GATE" }),
        el("div", { class: "sec-body" }, [
          el("div", { class: "sec-name", text: "🎁 Opening Gift Gate (always stays first)" }),
          el("small", { class: "muted", text: "Visitors tap the wrapped gift box to reveal the site. Turn off to open straight on the Hero." }),
        ]),
        el("div", { class: "sec-actions" }, [
          el("input", {
            type: "checkbox",
            class: "switch",
            "aria-label": "Enable opening gift gate",
            checked: g.enabled !== false,
            onchange: function (e) { g.enabled = e.target.checked; markDirty(); },
          }),
        ]),
      ]);

      return [
        paneHeader("Sections Order & Visibility", "Drag rows (or use ↑ / ↓ on phones) to reorder the website. Numbers update automatically for the floating \"little moments\" chapter list."),
        el("div", { class: "panel" }, [
          el("div", { class: "panel-title" }, [
            el("span", { text: "Opening Gate" }),
          ]),
          pinnedGate,
        ]),
        el("div", { class: "panel" }, [
          el("div", { class: "panel-title" }, [
            el("span", { text: "Page Sections (" + visibleTotal + " of " + secs.length + " visible)" }),
            el("button", {
              type: "button",
              class: "btn ghost sm",
              text: "Reset default order",
              onclick: function () {
                var byId = {};
                secs.forEach(function (s) { byId[s.id] = s; });
                state.draft.sections = DEFAULT_SECTIONS.map(function (d) {
                  return byId[d.id] ? { id: d.id, label: byId[d.id].label || d.label, visible: true } : Object.assign({}, d);
                });
                markDirty();
                renderActiveTab();
                showToast("Sections reset to default order and shown.");
              },
            }),
          ]),
          list,
        ]),
      ];
    },

    theme: function () {
      var DEFAULT_THEME = {
        preset: "pink-floral",
        colors: {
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
          inkMuted: "#8C6C78",
        },
        fonts: {
          heading: "Cormorant Garamond",
          body: "Inter",
          handwriting: "Caveat",
        },
      };
      var PRESETS = [
        { id: "pink-floral", label: "🌸 Pink Floral (Default)", colors: DEFAULT_THEME.colors },
        {
          id: "lavender", label: "💜 Soft Lavender",
          colors: { bgBase: "#F9F6FF", bgPure: "#FEFDFF", bgSoft: "#E6D9FA", bgBlush: "#DECFF5", primary: "#9B7CD6", accent: "#B292EB", peony: "#CBB5F2", cream: "#F6F0FF", champagne: "#ECE0F8", leaf: "#91A99F", sage: "#B5C9C0", inkPrimary: "#3E3254", inkSecondary: "#5A4D70", inkMuted: "#7E7096" },
        },
        {
          id: "peach", label: "🍑 Warm Peach",
          colors: { bgBase: "#FFF9F4", bgPure: "#FFFDFA", bgSoft: "#FCE0CE", bgBlush: "#F9D0B6", primary: "#E79573", accent: "#F5A07D", peony: "#F5B89D", cream: "#FFF3E8", champagne: "#F8DEC8", leaf: "#96AC93", sage: "#B8CBB5", inkPrimary: "#543B32", inkSecondary: "#705348", inkMuted: "#917266" },
        },
        {
          id: "sage", label: "🌿 Sage Meadow",
          colors: { bgBase: "#F6FAF6", bgPure: "#FCFEFC", bgSoft: "#D9E8DB", bgBlush: "#C8DEC9", primary: "#7CA88A", accent: "#8DBB9B", peony: "#AED1B8", cream: "#EFF6EE", champagne: "#E2ECE0", leaf: "#7E9E84", sage: "#A5C0AA", inkPrimary: "#2E4235", inkSecondary: "#486051", inkMuted: "#6B8273" },
        },
      ];

      var th = state.draft.theme = state.draft.theme || JSON.parse(JSON.stringify(DEFAULT_THEME));
      th.colors = Object.assign({}, DEFAULT_THEME.colors, th.colors || {});
      th.fonts = Object.assign({}, DEFAULT_THEME.fonts, th.fonts || {});

      var colorField = function (label, key) {
        var hexInp = el("input", {
          type: "text",
          value: th.colors[key],
          oninput: function (e) {
            var v = e.target.value.trim();
            if (/^#[0-9a-f]{6}$/i.test(v)) {
              th.colors[key] = v.toUpperCase();
              pickInp.value = th.colors[key];
              th.preset = "custom";
              markDirty();
            }
          },
        });
        var pickInp = el("input", {
          type: "color",
          value: /^#[0-9a-f]{6}$/i.test(th.colors[key]) ? th.colors[key] : DEFAULT_THEME.colors[key],
          oninput: function (e) {
            th.colors[key] = e.target.value.toUpperCase();
            hexInp.value = th.colors[key];
            th.preset = "custom";
            markDirty();
          },
        });
        return el("label", { class: "field" }, [
          el("span", { text: label }),
          el("div", { class: "inline-row" }, [pickInp, hexInp]),
        ]);
      };

      var headingFonts = ["Cormorant Garamond", "Playfair Display", "Lora", "Merriweather", "DM Serif Display", "Libre Baskerville"];
      var bodyFonts = ["Inter", "Nunito", "Poppins", "DM Sans", "Quicksand", "Lato"];
      var handFonts = ["Caveat", "Dancing Script", "Pacifico", "Satisfy", "Great Vibes", "Kalam"];

      var presetRow = el("div", { class: "btn-row" });
      PRESETS.forEach(function (pr) {
        presetRow.appendChild(el("button", {
          type: "button",
          class: "btn sm " + (th.preset === pr.id ? "primary" : "ghost"),
          text: pr.label,
          onclick: function () {
            th.preset = pr.id;
            th.colors = Object.assign({}, pr.colors);
            if (state.draft.meta) state.draft.meta.themeColor = pr.colors.bgBase;
            markDirty();
            renderActiveTab();
          },
        }));
      });

      return [
        paneHeader("Theme & Fonts", "Customize your colors and fonts. Changes save to your draft — open the live preview to see them immediately."),
        el("div", { class: "panel" }, [
          el("div", { class: "panel-title" }, [
            el("span", { text: "Quick Theme Presets" }),
            el("button", {
              type: "button",
              class: "btn ghost sm",
              text: "Reset to default pink floral theme",
              onclick: function () {
                state.draft.theme = JSON.parse(JSON.stringify(DEFAULT_THEME));
                if (state.draft.meta) state.draft.meta.themeColor = DEFAULT_THEME.colors.bgBase;
                markDirty();
                renderActiveTab();
                showToast("Reset to the default pink floral theme.");
              },
            }),
          ]),
          presetRow,
        ]),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Backgrounds" }),
          el("div", { class: "grid-2" }, [
            colorField("Main background", "bgBase"),
            colorField("Soft white surface", "bgPure"),
            colorField("Soft tint gradient", "bgSoft"),
            colorField("Blush wash", "bgBlush"),
          ]),
        ]),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Accents & Botanicals" }),
          el("div", { class: "grid-2" }, [
            colorField("Primary accent", "primary"),
            colorField("Highlight / buttons", "accent"),
            colorField("Secondary petal", "peony"),
            colorField("Cream highlight", "cream"),
            colorField("Champagne warmth", "champagne"),
            colorField("Leaf green", "leaf"),
            colorField("Sage green", "sage"),
          ]),
        ]),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Text Colors" }),
          el("div", { class: "grid-3" }, [
            colorField("Headings", "inkPrimary"),
            colorField("Body text", "inkSecondary"),
            colorField("Muted labels", "inkMuted"),
          ]),
        ]),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Fonts" }),
          el("div", { class: "grid-3" }, [
            fieldSelect("Heading font", th.fonts.heading, headingFonts, function (v) { th.fonts.heading = v; }),
            fieldSelect("Body font", th.fonts.body, bodyFonts, function (v) { th.fonts.body = v; }),
            fieldSelect("Handwriting font", th.fonts.handwriting, handFonts, function (v) { th.fonts.handwriting = v; }),
          ]),
          el("small", { class: "muted", text: "Fonts outside the default set are loaded automatically from Google Fonts when visitors open the page." }),
        ]),
      ];
    },

    publish: function () {
      var m = state.meta || {};
      var hasChanges = !!m.hasUnpublishedChanges || state.dirty;
      var fmtDate = function (iso) {
        if (!iso) return "Not yet";
        try { return new Date(iso).toLocaleString(); } catch (e) { return String(iso); }
      };

      var publishBtn = el("button", {
        type: "button",
        class: "btn primary",
        text: "Publish live",
        disabled: !state.previewConfirmed,
        onclick: function () {
          publishBtn.disabled = true;
          var ensureSaved = state.dirty ? saveDraft(true) : Promise.resolve();
          ensureSaved.then(function () {
            return apiFetch("/api/admin/publish", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ previewConfirmed: true }),
            });
          }).then(function (res) {
            state.meta = res.meta || state.meta;
            state.previewConfirmed = false;
            setStatus("saved", "Published live");
            showToast("Published! Your changes are now live.");
            renderActiveTab();
          }).catch(function (err) {
            showToast(err.message, true);
            showValidationErrors(err.details && err.details.length ? err.details : [err.message]);
            publishBtn.disabled = !state.previewConfirmed;
          });
        },
      });

      var confirmCb = el("input", {
        type: "checkbox",
        checked: state.previewConfirmed,
        onchange: function (e) {
          state.previewConfirmed = e.target.checked;
          publishBtn.disabled = !state.previewConfirmed;
        },
      });

      var importStatus = el("small", { class: "muted", text: "" });
      var importInput = el("input", {
        type: "file",
        accept: ".zip,.json,application/zip,application/json",
        onchange: function (e) {
          var f = e.target.files && e.target.files[0];
          if (!f) return;
          importBackup(f, importStatus).then(function () {
            e.target.value = "";
            renderActiveTab();
          }).catch(function (err) {
            importStatus.textContent = "Import failed: " + err.message;
            showToast(err.message, true);
            e.target.value = "";
          });
        },
      });

      var clearConfirmInput = el("input", { type: "text", placeholder: "Type CLEAR to confirm" });
      var clearBtn = el("button", {
        type: "button",
        class: "btn danger",
        text: "Clear all content & media",
        disabled: true,
        onclick: function () {
          clearBtn.disabled = true;
          apiFetch("/api/admin/clear", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ confirm: "CLEAR" }),
          }).then(function (res) {
            state.draft = res.data;
            state.meta = res.meta || {};
            state.dirty = false;
            state.previewConfirmed = false;
            setStatus("saved", "Cleared to blank template");
            showToast("Cleared! Deleted " + (res.deletedMedia || 0) + " uploaded file(s).");
            populatePreviewJump();
            if (state.previewOpen) refreshPreview();
            renderActiveTab();
          }).catch(function (err) {
            showToast(err.message, true);
            clearBtn.disabled = clearConfirmInput.value.trim() !== "CLEAR";
          });
        },
      });
      clearConfirmInput.addEventListener("input", function () {
        clearBtn.disabled = clearConfirmInput.value.trim() !== "CLEAR";
      });

      return [
        paneHeader("Preview, Publish & Backup", "Review your draft in the live preview before publishing it live. Changes only go public when you click Publish."),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Publish Status" }),
          el("div", { class: "status-grid" }, [
            el("div", { class: "stat-tile" }, [
              el("span", { text: "Status" }),
              el("strong", { text: hasChanges ? "Unpublished draft changes" : "Live site is up to date" }),
            ]),
            el("div", { class: "stat-tile" }, [
              el("span", { text: "Last Draft Saved" }),
              el("strong", { text: fmtDate(m.draftUpdatedAt) }),
            ]),
            el("div", { class: "stat-tile" }, [
              el("span", { text: "Last Published" }),
              el("strong", { text: fmtDate(m.publishedUpdatedAt) }),
            ]),
            el("div", { class: "stat-tile" }, [
              el("span", { text: "Uploaded Files in Draft" }),
              el("strong", { text: String(collectDraftMediaIds().length) }),
            ]),
          ]),
          el("label", { class: "confirm-check" }, [
            confirmCb,
            el("span", { text: "I have opened the live preview and checked that my draft looks right before publishing." }),
          ]),
          el("div", { class: "btn-row" }, [
            el("button", { type: "button", class: "btn ghost", text: "Open live preview", onclick: function () { setPreviewOpen(true); } }),
            publishBtn,
            el("button", {
              type: "button",
              class: "btn ghost",
              text: "Discard draft",
              onclick: function () {
                if (!window.confirm("Discard all unpublished changes and revert to the live site?")) return;
                apiFetch("/api/admin/discard", { method: "POST" }).then(function (res) {
                  state.draft = res.data;
                  state.meta = res.meta || {};
                  state.dirty = false;
                  state.previewConfirmed = false;
                  setStatus("saved", "Draft discarded");
                  showToast("Draft reverted to the live site.");
                  populatePreviewJump();
                  if (state.previewOpen) refreshPreview();
                  renderActiveTab();
                }).catch(function (err) { showToast(err.message, true); });
              },
            }),
          ]),
        ]),
        el("div", { class: "panel" }, [
          el("h3", { class: "panel-title", text: "Backup & Restore" }),
          el("p", { class: "muted", text: "Download a full ZIP backup (text + uploaded photos/audio) before reusing the site for someone else." }),
          el("div", { class: "btn-row" }, [
            el("button", { type: "button", class: "btn primary", text: "Export full backup (ZIP)", onclick: function () { exportZipBackup(); } }),
            el("button", { type: "button", class: "btn ghost", text: "Export text only (JSON)", onclick: function () { exportJsonBackup(); } }),
            el("label", { class: "btn ghost file-label" }, ["Import backup (ZIP or JSON)", importInput]),
          ]),
          importStatus,
        ]),
        el("div", { class: "panel danger-panel" }, [
          el("h3", { class: "panel-title", text: "Danger Zone — Clear All Content" }),
          el("p", { class: "muted", text: "Resets both draft and live site back to the blank template and permanently deletes all uploaded photos and audio." }),
          el("label", { class: "field" }, [
            el("span", { text: "Type CLEAR to enable the reset button" }),
            clearConfirmInput,
          ]),
          el("div", { class: "btn-row" }, [clearBtn]),
        ]),
      ];
    },
  };

  function renderActiveTab() {
    var pane = $("#editorPane");
    if (!pane || !state.draft) return;
    pane.innerHTML = "";
    var builder = TABS[state.tab] || TABS.general;
    builder().forEach(function (node) {
      if (node) pane.appendChild(node);
    });
    updateReasonsBadge();
  }

  /* ---------------------------------------------------------------------------
     Live Split Preview & ZIP/JSON Backup Helpers (Step 5)
     --------------------------------------------------------------------------- */
  function setPreviewOpen(open) {
    state.previewOpen = !!open;
    var pane = $("#previewPane");
    var ws = $(".workspace");
    var btn = $("#previewToggleBtn");
    if (pane) pane.hidden = !state.previewOpen;
    if (ws) ws.classList.toggle("with-preview", state.previewOpen);
    if (btn) {
      btn.setAttribute("aria-pressed", state.previewOpen ? "true" : "false");
      btn.classList.toggle("active-seg", state.previewOpen);
    }
    if (state.previewOpen) {
      populatePreviewJump();
      refreshPreview();
    }
  }

  function refreshPreview() {
    var frame = $("#previewFrame");
    if (!frame) return;
    frame.src = "/?preview=draft&_t=" + Date.now();
  }

  function populatePreviewJump() {
    var sel = $("#pvJump");
    if (!sel || !state.draft) return;
    var prevVal = sel.value;
    sel.innerHTML = "";
    sel.appendChild(el("option", { value: "", text: "Jump to…" }));
    var reasonsCount = (((state.draft.content || {}).reasons || {}).items || []).length;
    (state.draft.sections || []).forEach(function (s, idx) {
      if (s.visible === false) return;
      var lbl = String(s.label || s.id).replace(/\{count\}/g, String(reasonsCount));
      sel.appendChild(el("option", { value: s.id, text: String(idx + 1).padStart(2, "0") + " — " + lbl }));
    });
    if (prevVal) sel.value = prevVal;
  }

  function collectDraftMediaIds() {
    var ids = {};
    var cfg = state.draft;
    if (!cfg) return [];
    var add = function (id) { if (id && /^[a-f0-9-]{8,64}$/i.test(id)) ids[id] = true; };
    var scanUrl = function (u) {
      if (typeof u === "string") {
        var m = u.match(/\/api\/media\/([a-f0-9-]{8,64})/i);
        if (m) add(m[1]);
      }
    };
    add(cfg.content && cfg.content.hero && cfg.content.hero.photoMediaId);
    scanUrl(cfg.content && cfg.content.hero && cfg.content.hero.photo);
    ((cfg.content && cfg.content.gallery && cfg.content.gallery.photos) || []).forEach(function (p) { add(p.mediaId); scanUrl(p.src); });
    ((cfg.content && cfg.content.roseMemory && cfg.content.roseMemory.cards) || []).forEach(function (c) { add(c.mediaId); scanUrl(c.src); });
    add(cfg.audio && cfg.audio.voiceNote && cfg.audio.voiceNote.mediaId);
    scanUrl(cfg.audio && cfg.audio.voiceNote && cfg.audio.voiceNote.url);
    Object.keys((cfg.audio && cfg.audio.tracks) || {}).forEach(function (k) {
      var tr = cfg.audio.tracks[k];
      if (tr) { add(tr.mediaId); scanUrl(tr.url); }
    });
    Object.keys((cfg.media && cfg.media.manifest) || {}).forEach(add);
    return Object.keys(ids);
  }

  function downloadBlob(blob, filename) {
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () {
      if (a.parentNode) a.parentNode.removeChild(a);
      URL.revokeObjectURL(url);
    }, 300);
  }

  function exportJsonBackup() {
    if (!state.draft) return;
    var stamp = new Date().toISOString().slice(0, 10);
    var blob = new Blob([JSON.stringify(state.draft, null, 2)], { type: "application/json" });
    downloadBlob(blob, "celebration-text-backup-" + stamp + ".json");
    showToast("Downloaded text backup (JSON).");
  }

  function exportZipBackup() {
    if (!state.draft) return;
    if (!window.fflate || !fflate.zipSync) {
      showToast("ZIP helper failed to load. Use Export text only (JSON).", true);
      return;
    }
    var ids = collectDraftMediaIds();
    var files = { "content.json": fflate.strToU8(JSON.stringify(state.draft, null, 2)) };
    var manifest = (state.draft.media && state.draft.media.manifest) || {};
    var done = 0;

    showToast(ids.length ? ("Packing " + ids.length + " media file(s)…") : "Creating ZIP backup…");
    var chain = Promise.resolve();
    ids.forEach(function (id) {
      chain = chain.then(function () {
        return fetch("/api/media/" + encodeURIComponent(id), { credentials: "same-origin" }).then(function (res) {
          if (!res.ok) return;
          return res.arrayBuffer().then(function (ab) {
            var ext = (manifest[id] && manifest[id].ext) || "bin";
            files["media/" + id + "." + ext] = new Uint8Array(ab);
            done++;
          });
        }).catch(function () {});
      });
    });

    chain.then(function () {
      var zipped = fflate.zipSync(files, { level: 0 });
      var stamp = new Date().toISOString().slice(0, 10);
      downloadBlob(new Blob([zipped], { type: "application/zip" }), "celebration-backup-" + stamp + ".zip");
      showToast("ZIP backup ready (" + done + " media file(s) included).");
    }).catch(function (err) {
      showToast("Export failed: " + err.message, true);
    });
  }

  function rewriteMediaRefs(obj, idMap) {
    if (!obj || typeof obj !== "object") return obj;
    if (Array.isArray(obj)) return obj.map(function (v) { return rewriteMediaRefs(v, idMap); });
    var out = {};
    Object.keys(obj).forEach(function (k) {
      var v = obj[k];
      if (k === "mediaId" || k === "photoMediaId") {
        out[k] = (v && idMap[v]) ? idMap[v].id : v;
      } else if (typeof v === "string" && v.indexOf("/api/media/") === 0) {
        var m = v.match(/\/api\/media\/([a-f0-9-]{8,64})/i);
        out[k] = (m && idMap[m[1]]) ? idMap[m[1]].url : v;
      } else if (typeof v === "object" && v !== null) {
        out[k] = rewriteMediaRefs(v, idMap);
      } else {
        out[k] = v;
      }
    });
    return out;
  }

  function guessMime(ext) {
    var m = { jpg: "image/jpeg", jpeg: "image/jpeg", png: "image/png", webp: "image/webp", mp3: "audio/mpeg", wav: "audio/wav", ogg: "audio/ogg", m4a: "audio/mp4", aac: "audio/aac" };
    return m[(ext || "").toLowerCase()] || "application/octet-stream";
  }

  function importBackup(file, statusEl) {
    var name = (file.name || "").toLowerCase();
    if (name.endsWith(".json")) {
      statusEl.textContent = "Reading JSON backup…";
      return file.text().then(function (txt) {
        var parsed = JSON.parse(txt);
        if (!parsed || parsed.schemaVersion !== 1) throw new Error("Not a valid celebration backup (schemaVersion must be 1).");
        state.draft = parsed;
        state.previewConfirmed = false;
        statusEl.textContent = "Saving imported draft…";
        return saveDraft(false).then(function () {
          statusEl.textContent = "JSON backup imported into your draft!";
        });
      });
    }

    if (!window.fflate || !fflate.unzipSync) {
      return Promise.reject(new Error("ZIP helper failed to load."));
    }
    statusEl.textContent = "Unzipping backup…";
    return file.arrayBuffer().then(function (ab) {
      var entries = fflate.unzipSync(new Uint8Array(ab));
      if (!entries["content.json"]) throw new Error("ZIP backup is missing content.json.");
      var parsed = JSON.parse(fflate.strFromU8(entries["content.json"]));
      if (!parsed || parsed.schemaVersion !== 1) throw new Error("content.json is invalid (schemaVersion must be 1).");

      var mediaKeys = Object.keys(entries).filter(function (k) { return /^media\/[a-f0-9-]{8,64}\.[a-z0-9]+$/i.test(k); });
      var idMap = {};
      var newManifest = {};
      var idx = 0;

      var chain = Promise.resolve();
      mediaKeys.forEach(function (entryKey) {
        chain = chain.then(function () {
          idx++;
          statusEl.textContent = "Uploading media " + idx + " / " + mediaKeys.length + "…";
          var match = entryKey.match(/^media\/([a-f0-9-]{8,64})\.([a-z0-9]+)$/i);
          var oldId = match[1];
          var ext = match[2].toLowerCase();
          var kind = ["mp3", "wav", "ogg", "m4a", "aac"].indexOf(ext) !== -1 ? "audio" : "image";
          var mime = guessMime(ext);
          var rawBytes = entries[entryKey];
          var q = "?kind=" + kind + "&filename=" + encodeURIComponent(oldId + "." + ext);
          return fetch("/api/admin/media" + q, {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": mime },
            body: rawBytes,
          }).then(function (res) {
            return res.json().then(function (data) {
              if (!res.ok) throw new Error(data.error || ("Media upload failed for " + entryKey));
              idMap[oldId] = data;
              newManifest[data.id] = { id: data.id, kind: kind, filename: data.filename, contentType: data.contentType, ext: data.ext, size: data.size, url: data.url };
            });
          });
        });
      });

      return chain.then(function () {
        var rewritten = rewriteMediaRefs(parsed, idMap);
        rewritten.media = { manifest: newManifest };
        state.draft = rewritten;
        state.previewConfirmed = false;
        statusEl.textContent = "Saving restored draft…";
        return saveDraft(false).then(function () {
          statusEl.textContent = "Backup restored (" + mediaKeys.length + " media file(s) uploaded)!";
          showToast("Backup restored into your draft.");
        });
      });
    });
  }

  /* ---------------------------------------------------------------------------
     Views & Boot
     --------------------------------------------------------------------------- */
  function showLogin(msg, unconfigured) {
    $("#authLoading").hidden = true;
    $("#adminApp").hidden = true;
    $("#loginView").hidden = false;
    $("#unconfiguredAlert").hidden = !unconfigured;
    var errEl = $("#loginError");
    if (msg) {
      errEl.textContent = msg;
      errEl.hidden = false;
    } else {
      errEl.hidden = true;
    }
    var pw = $("#loginPassword");
    if (pw && !unconfigured) setTimeout(function () { pw.focus(); }, 60);
  }

  function enterApp() {
    $("#authLoading").hidden = true;
    $("#loginView").hidden = true;
    $("#adminApp").hidden = false;
    setStatus("saving", "Loading draft…");
    apiFetch("/api/admin/draft").then(function (res) {
      state.draft = res.data;
      state.meta = res.meta || {};
      state.dirty = false;
      setStatus("saved", state.meta.hasUnpublishedChanges ? "Unpublished draft" : "All changes saved");
      renderActiveTab();
    }).catch(function (err) {
      if (err.status === 401) {
        showLogin("Please sign in again.");
      } else {
        setStatus("error", "Could not load draft");
        showValidationErrors([err.message]);
      }
    });
  }

  function bindShell() {
    var togglePwd = $("#togglePwdBtn");
    if (togglePwd) {
      togglePwd.addEventListener("click", function () {
        var inp = $("#loginPassword");
        var isPwd = inp.type === "password";
        inp.type = isPwd ? "text" : "password";
        togglePwd.setAttribute("aria-label", isPwd ? "Hide password" : "Show password");
      });
    }

    $("#loginForm").addEventListener("submit", function (e) {
      e.preventDefault();
      var btn = $("#loginSubmit");
      var pw = $("#loginPassword").value;
      btn.disabled = true;
      $("#loginError").hidden = true;
      apiFetch("/api/admin/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password: pw }),
      }).then(function () {
        $("#loginPassword").value = "";
        enterApp();
      }).catch(function (err) {
        $("#loginError").textContent = err.message;
        $("#loginError").hidden = false;
      }).finally(function () {
        btn.disabled = false;
      });
    });

    $("#saveNowBtn").addEventListener("click", function () { saveDraft(false); });
    $("#previewToggleBtn").addEventListener("click", function () { setPreviewOpen(!state.previewOpen); });
    $("#pvCloseBtn").addEventListener("click", function () { setPreviewOpen(false); });
    $("#pvRefreshBtn").addEventListener("click", refreshPreview);
    $("#pvMobileBtn").addEventListener("click", function () {
      $("#previewStage").className = "preview-stage is-mobile";
      $("#previewPane").classList.remove("desktop-wide");
      $("#pvMobileBtn").classList.add("active-seg");
      $("#pvDesktopBtn").classList.remove("active-seg");
    });
    $("#pvDesktopBtn").addEventListener("click", function () {
      $("#previewStage").className = "preview-stage is-desktop";
      $("#previewPane").classList.add("desktop-wide");
      $("#pvDesktopBtn").classList.add("active-seg");
      $("#pvMobileBtn").classList.remove("active-seg");
    });
    $("#pvJump").addEventListener("change", function (e) {
      var sid = e.target.value;
      if (!sid) return;
      try {
        var doc = $("#previewFrame").contentDocument;
        var target = doc && doc.getElementById(sid);
        if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
      } catch (err) {}
    });
    $("#logoutBtn").addEventListener("click", function () {
      apiFetch("/api/admin/logout", { method: "POST" }).finally(function () {
        state.draft = null;
        showLogin("");
      });
    });

    var sidebar = $("#sidebar");
    var backdrop = $("#sidebarBackdrop");
    function closeMenu() { sidebar.classList.remove("open"); backdrop.hidden = true; }
    $("#menuToggle").addEventListener("click", function () {
      var open = sidebar.classList.toggle("open");
      backdrop.hidden = !open;
    });
    backdrop.addEventListener("click", closeMenu);

    $$(".nav-item").forEach(function (btn) {
      btn.addEventListener("click", function () {
        $$(".nav-item").forEach(function (b) { b.classList.remove("active"); });
        btn.classList.add("active");
        state.tab = btn.dataset.tab;
        closeMenu();
        renderActiveTab();
        window.scrollTo({ top: 0, behavior: "instant" });
      });
    });

    window.addEventListener("beforeunload", function (e) {
      if (state.dirty) {
        e.preventDefault();
        e.returnValue = "";
      }
    });
  }

  function boot() {
    bindShell();
    apiFetch("/api/admin/me").then(function (me) {
      if (!me.configured) {
        showLogin("", true);
      } else if (me.authenticated) {
        enterApp();
      } else {
        showLogin("");
      }
    }).catch(function () {
      showLogin("Could not reach the backend API. Run with `npx vercel dev` locally so /api/* functions are available.");
    });
  }

  boot();
})();
