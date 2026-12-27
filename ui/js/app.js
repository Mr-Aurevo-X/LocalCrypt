/* SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Mr-Aurevo-X
 *
 * LocalCrypt interface. Every operation goes through the Python host
 * (window.pywebview.api, see localcrypt/web_api.py): keys and the vault never
 * live here. Text from the host is always inserted with textContent / value.
 */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const I18N = window.LocalCryptI18n;
  const t = I18N.t;
  const TOUCH_EVERY_MS = 20000;

  const state = {
    boot: null,
    page: "aes",
    funMode: "morse",
    keys: null,
    updateUrl: "",
    updateChecked: false,
    lastTouch: 0,
    aboutClicks: 0,
    aes: null,
    lockReason: "",
    legalTab: "terms",
  };

  // ----- host bridge -----

  function hostApi() {
    return new Promise((resolve) => {
      if (window.pywebview && window.pywebview.api) {
        resolve(window.pywebview.api);
        return;
      }
      window.addEventListener("pywebviewready", () => resolve(window.pywebview.api), { once: true });
    });
  }

  async function call(name, ...args) {
    const api = await hostApi();
    let res;
    try {
      res = await api[name](...args);
    } catch (_) {
      res = { ok: false, error: t("noResponse") };
    }
    if (!res || res.ok === false) {
      setStatus((res && res.error) || t("error"), true);
      return null;
    }
    return res;
  }

  // Events pushed by the host (idle lock).
  window.LocalCryptHost = {
    onEvent(msg) {
      if (msg && msg.event === "locked") onLocked(msg.reason);
    },
  };

  // text: a string, or a function that builds it with t() so a language switch can redraw it.
  function setStatus(text, isError) {
    state.status = { render: typeof text === "function" ? text : null, isError: Boolean(isError) };
    const el = $("status");
    el.textContent = typeof text === "function" ? text() : text;
    el.classList.toggle("error", Boolean(isError));
  }

  function refreshStatus() {
    if (!state.status) return;
    if (state.status.render) setStatus(state.status.render, state.status.isError);
    else setStatus("", false); // text from Python, in the former language
  }

  async function busy(button, fn) {
    if (button) button.disabled = true;
    try {
      return await fn();
    } finally {
      if (button) button.disabled = false;
    }
  }

  function touch() {
    const now = Date.now();
    if (now - state.lastTouch < TOUCH_EVERY_MS) return;
    state.lastTouch = now;
    hostApi().then((api) => api.touch()).catch(() => {});
  }

  // ----- legal documents (Markdown shown as plain DOM nodes, never as HTML) -----

  function inline(parent, text) {
    const plain = text.replace(/\[([^\]]+)\]\(([^)]+)\)/g, "$1 ($2)").replace(/`([^`]+)`/g, "$1");
    for (const part of plain.split(/(\*\*[^*]+\*\*)/)) {
      if (!part) continue;
      if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
        const strong = document.createElement("strong");
        strong.textContent = part.slice(2, -2);
        parent.append(strong);
      } else {
        parent.append(document.createTextNode(part));
      }
    }
  }

  function renderLegal(el, md) {
    el.replaceChildren();
    const isItem = (l) => /^\s*([-*]|\d+\.)\s+/.test(l);
    for (const block of md.replace(/\r/g, "").split(/\n\s*\n/)) {
      let lines = block.split("\n").filter((l) => l.trim());
      if (!lines.length) continue;
      if (/^#{1,6}\s/.test(lines[0])) {
        const h = document.createElement("h4");
        inline(h, lines[0].replace(/^#+\s*/, ""));
        el.append(h);
        lines = lines.slice(1);
        if (!lines.length) continue;
      }
      if (/^-{3,}$/.test(lines[0].trim()) && lines.length === 1) {
        el.append(document.createElement("hr"));
      } else if (lines.every((l) => l.trim().startsWith("|"))) {
        const pre = document.createElement("p");
        pre.className = "mono legal-table";
        pre.textContent = lines.join("\n");
        el.append(pre);
      } else if (isItem(lines[0])) {
        const ul = document.createElement("ul");
        let items = [];
        for (const l of lines) {
          if (isItem(l)) items.push(l.replace(/^\s*([-*]|\d+\.)\s+/, ""));
          else items[items.length - 1] += " " + l.trim();
        }
        for (const item of items) {
          const li = document.createElement("li");
          inline(li, item);
          ul.append(li);
        }
        el.append(ul);
      } else {
        const para = document.createElement("p");
        inline(para, lines.map((l) => l.trim()).join(" "));
        el.append(para);
      }
    }
  }

  // ----- dialogs -----

  function confirmBox(title, text, yesLabel) {
    const dlg = $("confirmDialog");
    $("confirmTitle").textContent = title;
    $("confirmText").textContent = text;
    $("confirmYes").textContent = yesLabel || t("continue");
    dlg.returnValue = "";
    dlg.showModal();
    return new Promise((resolve) => {
      dlg.addEventListener("close", () => resolve(dlg.returnValue === "yes"), { once: true });
    });
  }

  function keyNameBox(title, text, defaultName, withHint) {
    const dlg = $("keyDialog");
    $("keyDialogTitle").textContent = title;
    $("keyDialogText").textContent = text;
    $("keyName").value = defaultName;
    $("keyHint").value = "";
    $("keyHintRow").hidden = !withHint;
    dlg.returnValue = "";
    dlg.showModal();
    $("keyName").select();
    return new Promise((resolve) => {
      dlg.addEventListener(
        "close",
        () => {
          const name = $("keyName").value.trim();
          resolve(dlg.returnValue === "yes" && name ? { name, hint: $("keyHint").value } : null);
        },
        { once: true }
      );
    });
  }

  function clearPasswordFields() {
    for (const id of ["pwOld", "pwNew", "pwConfirm"]) $(id).value = "";
  }

  function openPasswordDialog() {
    clearPasswordFields();
    $("pwError").textContent = "";
    $("pwDialog").showModal();
    $("pwOld").focus();
  }

  async function submitPasswordChange(ev) {
    ev.preventDefault();
    $("pwError").textContent = "";
    const res = await busy($("pwSubmit"), async () => {
      const api = await hostApi();
      try {
        return await api.vault_change_password($("pwOld").value, $("pwNew").value, $("pwConfirm").value);
      } catch (_) {
        return { ok: false, error: t("noResponse") };
      }
    });
    if (!res || !res.ok) {
      $("pwError").textContent = (res && res.error) || t("error");
      return;
    }
    $("pwDialog").close();
    setStatus(() => t("changePwDone"));
  }

  function closeDialogs() {
    document.querySelectorAll("dialog[open]").forEach((d) => d.close());
    $("qrImage").removeAttribute("src");
  }

  // ----- screens -----

  function show(screen) {
    for (const id of ["gateLoading", "gateLegal", "gateVault", "shell"]) $(id).hidden = id !== screen;
  }

  async function showLegalGate() {
    show("gateLegal");
    const terms = await call("legal_text", legalDoc("terms"));
    const note = await call("legal_text", legalDoc("localcrypt"));
    renderLegal($("legalGateText"), (terms ? terms.text : "") + "\n\n---\n\n" + (note ? note.text : ""));
  }

  function legalDoc(doc) {
    return doc + "." + I18N.getLang() + ".md";
  }

  function vaultGateTexts() {
    const create = !state.boot.vaultExists;
    const reason = state.lockReason;
    $("vaultTitle").textContent = t(create ? "vaultCreateTitle" : "vaultUnlockTitle");
    $("vaultIntro").textContent = create
      ? t("vaultIntroCreate")
      : reason === "idle"
        ? t("vaultIntroIdle", { n: state.boot.idleLockMinutes })
        : reason === "user"
          ? t("vaultIntroUser")
          : t("vaultIntro");
    $("vaultPwLabel").textContent = create ? t("vaultPwMin", { n: state.boot.minMasterLen }) : t("vaultPw");
    $("vaultConfirmRow").hidden = !create;
    $("vaultSubmit").textContent = t(create ? "vaultCreateBtn" : "vaultUnlockBtn");
  }

  function showVaultGate(reason) {
    state.lockReason = reason;
    vaultGateTexts();
    $("vaultPw").value = "";
    $("vaultConfirm").value = "";
    $("vaultError").textContent = "";
    show("gateVault");
    $("vaultPw").focus();
  }

  async function submitVault(ev) {
    ev.preventDefault();
    const pw = $("vaultPw").value;
    const create = !state.boot.vaultExists;
    $("vaultError").textContent = "";
    const res = await busy($("vaultSubmit"), async () => {
      $("vaultSubmit").textContent = t(create ? "creating" : "unlocking");
      const api = await hostApi();
      try {
        return create ? await api.vault_create(pw, $("vaultConfirm").value) : await api.vault_unlock(pw);
      } catch (_) {
        return { ok: false, error: t("noResponse") };
      }
    });
    $("vaultPw").value = "";
    $("vaultConfirm").value = "";
    if (!res || !res.ok) {
      $("vaultSubmit").textContent = t(create ? "vaultCreateBtn" : "vaultUnlockBtn");
      $("vaultError").textContent = (res && res.error) || t("error");
      $("vaultPw").focus();
      return;
    }
    state.boot.vaultExists = true;
    await enterApp(() => t(create ? "vaultCreated" : "vaultUnlocked", { file: res.vaultFile }));
  }

  async function enterApp(message) {
    show("shell");
    goTo(state.page === "keys" ? "keys" : state.page);
    await refreshKeyState();
    await refreshKeyCount();
    setStatus(message);
    if (!state.updateChecked && state.boot.updateCheck) {
      state.updateChecked = true;
      checkUpdates(false);
    }
  }

  function clearSecrets() {
    $("aesPassphrase").value = "";
    $("aesPlain").value = "";
    $("aesCipher").value = "";
    $("funPlain").value = "";
    $("funCoded").value = "";
    $("keyList").replaceChildren();
  }

  function onLocked(reason) {
    closeDialogs();
    clearSecrets();
    showVaultGate(reason);
  }

  // ----- navigation -----

  function goTo(page) {
    if (state.page === "aes" && page !== "aes") {
      $("aesPassphrase").value = "";
      $("aesPlain").value = "";
      $("aesCipher").value = "";
    }
    state.page = page;
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.page === page));
    document.querySelectorAll(".page").forEach((p) => (p.hidden = p.id !== "page-" + page));
    if (page === "keys") refreshKeyList();
  }

  function setFunMode(mode) {
    state.funMode = mode;
    document.querySelectorAll(".seg").forEach((b) => {
      const on = b.dataset.mode === mode;
      b.classList.toggle("active", on);
      b.setAttribute("aria-checked", on ? "true" : "false");
    });
    $("funKeySubst").hidden = mode !== "subst";
    $("funKeyPoly").hidden = mode !== "poly";
  }

  // ----- key state -----

  function aesLabel() {
    const aes = state.aes;
    const label = $("aesKeyLabel");
    if (!aes) {
      label.textContent = t("noAesKey");
      label.classList.remove("loaded");
    } else {
      const kind = t(aes.raw ? "aesRawKind" : "aesPassKind");
      label.textContent = t("keyLabel", { name: aes.name, kind }) + (aes.hint ? t("hintSuffix", { hint: aes.hint }) : "");
      label.classList.add("loaded");
    }
  }

  function applyState(s) {
    if (!s) return;
    state.aes = s.aes;
    aesLabel();
    $("substMap").value = s.subst.map;
    $("polyKeyword").value = s.poly.keyword;
  }

  async function refreshKeyState() {
    const res = await call("key_state");
    if (res) applyState(res);
  }

  async function refreshKeyCount() {
    const res = await hostApi().then((api) => api.vault_list()).catch(() => null);
    $("navKeysCount").textContent = res && res.ok ? String(res.entries.length) : "";
  }

  async function refreshKeyList() {
    const res = await call("vault_list");
    const list = $("keyList");
    list.replaceChildren();
    if (!res) return;
    $("vaultPath").textContent = res.path;
    $("navKeysCount").textContent = String(res.entries.length);
    $("keyListEmpty").hidden = res.entries.length > 0;
    for (const entry of res.entries) {
      const li = document.createElement("li");
      li.className = "key-row";
      const text = document.createElement("div");
      text.className = "key-text";
      const label = document.createElement("span");
      label.textContent = entry.label;
      const file = document.createElement("span");
      file.className = "key-file";
      file.textContent = entry.filename;
      text.append(label, file);
      const tag = document.createElement("span");
      tag.className = "tag " + (entry.kind === "aes" ? "ok" : "warn");
      tag.textContent = entry.kind === "aes" ? "AES" : t("tagUnsafeOne");
      const load = document.createElement("button");
      load.type = "button";
      load.className = "btn small";
      load.textContent = t("loadBtn");
      load.addEventListener("click", () => loadFromVault(entry.id));
      const del = document.createElement("button");
      del.type = "button";
      del.className = "btn small danger";
      del.textContent = t("deleteBtn");
      del.addEventListener("click", () => deleteFromVault(entry.id, entry.label));
      li.append(text, tag, load, del);
      list.append(li);
    }
  }

  async function loadFromVault(id) {
    const res = await call("vault_load", id);
    if (!res) return;
    applyState(res.state);
    if (res.kind === "aes") {
      goTo("aes");
      setStatus(() => t("aesLoadedVault"));
    } else {
      goTo("fun");
      setFunMode(res.kind);
      setStatus(() => t(res.kind === "subst" ? "substLoadedVault" : "polyLoadedVault"));
    }
  }

  async function deleteFromVault(id, label) {
    if (!(await confirmBox(t("vaultTitleShort"), t("deleteConfirm", { label }), t("deleteBtn")))) return;
    if (await call("vault_delete", id)) {
      setStatus(() => t("keyDeleted"));
      refreshKeyList();
    }
  }

  // ----- key actions shared by AES and the fun ciphers -----

  function funFieldValue(kind) {
    return kind === "subst" ? $("substMap").value : kind === "poly" ? $("polyKeyword").value : "";
  }

  async function applyFunField(kind) {
    if (kind === "subst") {
      const res = await call("subst_apply", $("substMap").value);
      if (res) applyState(res.state);
      return Boolean(res);
    }
    if (kind === "poly") {
      const res = await call("poly_apply", $("polyKeyword").value);
      if (res) applyState(res.state);
      return Boolean(res);
    }
    return true;
  }

  async function aesIsRaw() {
    const res = await call("key_state");
    return Boolean(res && res.aes && res.aes.raw);
  }

  async function afterExport(res, whatKey) {
    if (!res || res.cancelled) return;
    setStatus(() => t("exportDone", { what: t(whatKey), path: res.path }));
    if (await confirmBox("LocalCrypt", t("openFolderQ", { what: t(whatKey), path: res.path }), t("openFolder"))) {
      call("reveal_last_export");
    }
  }

  async function keyAction(action, kind, button) {
    await busy(button, async () => {
      if (action === "import-file" || action === "import-qr") {
        const res = await call(action === "import-file" ? "key_import_file" : "key_import_qr", kind);
        if (!res || res.cancelled) return;
        applyState(res.state);
        setStatus(
          () => t(kind === "aes" ? "aesLoaded" : kind === "subst" ? "substLoaded" : "polyLoaded") +
            (res.name ? t("nameSuffix", { name: res.name }) : "") +
            (res.rawSecret ? t("rawSecretSuffix") : "")
        );
        return;
      }
      if (!(await applyFunField(kind))) return;
      if (action === "save-vault") {
        const res = await call("key_save_vault", kind, funFieldValue(kind));
        if (!res) return;
        applyState(res.state);
        setStatus(() => t(res.renamed ? "savedVaultRenamed" : "savedVault", { file: res.filename }));
        refreshKeyCount();
      } else if (action === "export-plain") {
        const extra = kind === "aes" && (await aesIsRaw()) ? "\n\n" + t("rawExtra") : "";
        const ok = await confirmBox(t("exportTitle"), t("exportText") + extra + "\n\n" + t("continueQ"));
        if (ok) await afterExport(await call("key_export_plain", kind, funFieldValue(kind)), "exportedFile");
      } else if (action === "show-qr") {
        const res = await call("key_qr_image", kind);
        if (!res) return;
        $("qrTitle").textContent = t("qrTitle", { name: res.name });
        $("qrImage").src = res.dataUrl;
        $("qrDialog").showModal();
      } else if (action === "save-qr" || action === "kit") {
        if (kind === "aes" && (await aesIsRaw()) && !(await confirmBox(t("rawKeyTitle"), t("rawShareWarning")))) return;
        const res = await call(action === "save-qr" ? "key_qr_save" : "key_kit_export", kind);
        await afterExport(res, action === "save-qr" ? "qrSaved" : "kitExported");
      }
    });
  }

  // ----- AES -----

  async function newAesKey(raw) {
    if (raw) {
      if (!(await confirmBox(t("newRawTitle"), t("newRawWarn")))) return;
    }
    const answer = await keyNameBox(
      t(raw ? "newRawTitle" : "newPassTitle"),
      t(raw ? "rawDesc" : "passDesc"),
      t(raw ? "defaultRawName" : "defaultPassName"),
      !raw
    );
    if (!answer) return;
    const res = await call("aes_new_key", raw ? "raw" : "passphrase", answer.name, answer.hint);
    if (!res) return;
    applyState(res.state);
    setStatus(() => t("newKeyCreated"));
  }

  // The host saves a new key in the vault before it encrypts anything with it.
  function keyKeptText(res) {
    return res.keySaved ? t("keyKept", { file: res.keySaved }) : "";
  }

  function showKeptKey(res) {
    if (res.keySaved) showAesKey(res.state);
  }

  function showAesKey(s) {
    state.aes = s.aes; // only this: the fields of the fun page may hold unsaved text
    aesLabel();
    refreshKeyCount();
  }

  async function aesText(encrypt, button) {
    await busy(button, async () => {
      setStatus(() => t(encrypt ? "encrypting" : "decrypting"));
      const pass = $("aesPassphrase").value;
      const res = encrypt
        ? await call("aes_encrypt_text", pass, $("aesPlain").value)
        : await call("aes_decrypt_text", pass, $("aesCipher").value);
      if (!res) return;
      $(encrypt ? "aesCipher" : "aesPlain").value = res.output;
      setStatus(() => t(encrypt ? "textEncrypted" : "textDecrypted") + keyKeptText(res));
      showKeptKey(res);
    });
  }

  async function aesFile(encrypt, button) {
    await busy(button, async () => {
      const res = await call(encrypt ? "aes_encrypt_file" : "aes_decrypt_file", $("aesPassphrase").value);
      if (!res && encrypt) {
        const now = await call("key_state"); // the key may be in the vault although the file could not be written
        if (now) showAesKey(now);
      }
      if (!res || res.cancelled) return;
      setStatus(() => (encrypt ? t("fileEncrypted", { name: res.name }) : t("fileDecrypted", { original: res.original, name: res.name })) + keyKeptText(res));
      showKeptKey(res);
    });
  }

  // ----- fun encodings -----

  async function funConvert(direction, button) {
    await busy(button, async () => {
      const encode = direction === "encode";
      const text = $(encode ? "funPlain" : "funCoded").value;
      const res = await call("fun_convert", direction, state.funMode, text, $("substMap").value, $("polyKeyword").value);
      if (!res) return;
      $(encode ? "funCoded" : "funPlain").value = res.output;
      applyState(res.state);
      const funMode = state.funMode;
      setStatus(() => {
        const mode = { morse: "Morse", binary: t("modeBinary"), subst: "Substitution", poly: "Substitution+" }[funMode];
        return t(encode ? "encoded" : "decoded", { mode });
      });
    });
  }

  // ----- vault page -----

  async function migrate(button) {
    await busy(button, async () => {
      const scan = await call("vault_migrate_scan");
      if (!scan) return;
      if (!scan.count) {
        setStatus(() => t("noJsonIn", { folder: scan.folder }));
        return;
      }
      const ok = await confirmBox(t("vaultTitleShort"), t("migrateQ", { n: scan.count }));
      if (!ok) return;
      const res = await call("vault_migrate");
      if (!res) return;
      refreshKeyList();
      setStatus(() => t("migrated", { n: res.count }));
      if (res.skipped && res.skipped.length) {
        const list = res.skipped.map((s) => `${s.name} : ${s.error}`).join("\n");
        await confirmBox(t("vaultTitleShort"), t("migrateSkipped", { n: res.skipped.length, list }), t("close"));
      }
      if (!res.count) return;
      if (await confirmBox(t("vaultTitleShort"), t("migrateDeleteQ", { n: res.count }), t("deleteBtn"))) {
        const del = await call("vault_delete_migrated");
        if (del) setStatus(() => t("migratedDeleted", { n: res.count, d: del.count }));
      }
    });
  }

  // ----- updates, about, donations -----

  async function checkUpdates(fromAbout) {
    if (fromAbout) $("aboutUpdateText").textContent = t("checking");
    const res = await call("update_check");
    if (!res) {
      if (fromAbout) $("aboutUpdateText").textContent = t("checkFailed");
      return;
    }
    state.updateUrl = res.updateAvailable ? res.releaseUrl : "";
    $("aboutUpdateText").textContent = res.message;
    $("aboutUpdateOpen").disabled = !state.updateUrl;
    if (res.updateAvailable && res.releaseUrl) {
      $("updateText").textContent = t("newVersion", { version: res.remote || res.message });
      $("updateBanner").hidden = false;
    }
  }

  async function loadLegalTab(doc) {
    state.legalTab = doc;
    document.querySelectorAll("#aboutLegalTabs .legal-tab").forEach((b) => b.classList.toggle("active", b.dataset.doc === doc));
    const res = await call("legal_text", legalDoc(doc));
    renderLegal($("aboutLegalBody"), res ? res.text : "");
    $("aboutLegalBody").scrollTop = 0;
  }

  function openAbout() {
    state.aboutClicks = 0;
    $("aboutTitle").textContent = state.boot.appName + " " + state.boot.version;
    $("aboutVersion").textContent = t("aboutVersion", { version: state.boot.version, legal: state.boot.legalVersion });
    $("aboutSourceUrl").textContent = state.boot.sourceUrl;
    $("aboutUpdateToggle").checked = state.boot.updateCheck;
    $("aboutUpdateOpen").disabled = !state.updateUrl;
    loadLegalTab("terms");
    $("aboutDialog").showModal();
    if (state.boot.updateCheck) checkUpdates(true);
    else $("aboutUpdateText").textContent = t("checkOff");
  }

  function onAboutTitleClick() {
    state.aboutClicks += 1;
    if (state.aboutClicks === 5) {
      $("aboutTitle").textContent =
        state.boot.appName + " " + state.boot.version + " · crafted by Mr-Aurevo (" + state.boot.buildOrigin + ")";
    }
  }

  // ----- language -----

  // Texts the page builds itself: rebuilt after a language change.
  function refreshTexts() {
    if (!state.boot) return;
    $("idleNote").textContent = t("idleNote", { n: state.boot.idleLockMinutes });
    vaultGateTexts();
    aesLabel();
    refreshStatus();
    if (!$("gateLegal").hidden) showLegalGate();
    if ($("aboutDialog").open) {
      $("aboutVersion").textContent = t("aboutVersion", { version: state.boot.version, legal: state.boot.legalVersion });
      loadLegalTab(state.legalTab || "terms");
    }
    if (state.page === "keys" && !$("shell").hidden) refreshKeyList();
  }

  async function changeLanguage(lang) {
    if (lang === I18N.getLang()) return;
    const res = await call("set_language", lang);
    if (!res) return;
    I18N.setLang(res.language);
    refreshTexts();
  }

  // ----- wiring -----

  function wire() {
    // Nothing may be dropped onto the window: the page would navigate to the file.
    for (const type of ["dragover", "drop"]) document.addEventListener(type, (e) => e.preventDefault());
    for (const type of ["keydown", "pointerdown", "input"]) document.addEventListener(type, touch, true);

    $("legalAccept").addEventListener("change", () => ($("legalOk").disabled = !$("legalAccept").checked));
    $("legalRefuse").addEventListener("click", () => call("quit"));
    $("legalOk").addEventListener("click", async () => {
      if (!$("legalAccept").checked) return;
      if (await call("accept_legal")) showVaultGate("");
    });
    $("vaultForm").addEventListener("submit", submitVault);
    $("vaultQuit").addEventListener("click", () => call("quit"));

    document.querySelectorAll(".nav-item").forEach((b) => b.addEventListener("click", () => goTo(b.dataset.page)));
    document.querySelectorAll(".seg").forEach((b) => b.addEventListener("click", () => setFunMode(b.dataset.mode)));
    document.querySelectorAll("[data-key-action]").forEach((b) =>
      b.addEventListener("click", () => keyAction(b.dataset.keyAction, b.dataset.kind, b))
    );
    document.querySelectorAll("[data-copy]").forEach((b) =>
      b.addEventListener("click", async () => {
        const res = await call("copy_text", $(b.dataset.copy).value);
        if (res) setStatus(() => t("copied", { n: res.clearAfter }));
      })
    );

    $("btnLock").addEventListener("click", async () => {
      if (await call("vault_lock")) onLocked("user");
    });
    $("btnAbout").addEventListener("click", openAbout);
    document.querySelectorAll(".hub-lang-switch [data-lang]").forEach((b) =>
      b.addEventListener("click", () => changeLanguage(b.dataset.lang))
    );

    $("aesNewPass").addEventListener("click", () => newAesKey(false));
    $("aesNewRaw").addEventListener("click", () => newAesKey(true));
    $("aesEncrypt").addEventListener("click", (e) => aesText(true, e.currentTarget));
    $("aesDecrypt").addEventListener("click", (e) => aesText(false, e.currentTarget));
    $("aesEncryptFile").addEventListener("click", (e) => aesFile(true, e.currentTarget));
    $("aesDecryptFile").addEventListener("click", (e) => aesFile(false, e.currentTarget));
    $("aesForget").addEventListener("click", () => {
      $("aesPassphrase").value = "";
      $("aesPlain").value = "";
      $("aesCipher").value = "";
      setStatus(() => t("aesForgotten"));
    });

    $("funEncode").addEventListener("click", (e) => funConvert("encode", e.currentTarget));
    $("funDecode").addEventListener("click", (e) => funConvert("decode", e.currentTarget));
    $("substApply").addEventListener("click", async () => {
      if (await applyFunField("subst")) setStatus(() => t("substApplied"));
    });
    $("polyApply").addEventListener("click", async () => {
      if (await applyFunField("poly")) setStatus(() => t("polyApplied"));
    });

    $("keysRefresh").addEventListener("click", refreshKeyList);
    $("keysImport").addEventListener("click", async (e) => {
      const res = await busy(e.currentTarget, () => call("vault_import_file"));
      if (res && !res.cancelled) {
        setStatus(() => (res.renamed ? t("savedVaultRenamed", { file: res.name }) : t("importedVault", { name: res.name })));
        refreshKeyList();
      }
    });
    $("keysMigrate").addEventListener("click", (e) => migrate(e.currentTarget));
    $("keysChangePw").addEventListener("click", openPasswordDialog);
    $("pwForm").addEventListener("submit", submitPasswordChange);
    $("pwDialog").addEventListener("close", clearPasswordFields);
    $("keysOpenFolder").addEventListener("click", async () => {
      const res = await call("open_keys_folder");
      if (res) setStatus(() => t("folderOpened", { path: res.path }));
    });

    $("updateOpen").addEventListener("click", () => state.updateUrl && call("update_open", state.updateUrl));
    $("updateDismiss").addEventListener("click", () => ($("updateBanner").hidden = true));
    $("aboutTitle").addEventListener("click", onAboutTitleClick);
    $("aboutOpenSource").addEventListener("click", () => call("open_source"));
    $("aboutUpdateCheck").addEventListener("click", () => {
      if (state.boot.updateCheck) checkUpdates(true);
      else $("aboutUpdateText").textContent = t("checkOff");
    });
    $("aboutUpdateOpen").addEventListener("click", () => state.updateUrl && call("update_open", state.updateUrl));
    $("aboutUpdateToggle").addEventListener("change", async (e) => {
      const res = await call("update_set_enabled", e.currentTarget.checked);
      if (!res) return;
      state.boot.updateCheck = res.enabled;
      $("aboutUpdateText").textContent = t(res.enabled ? "checkOn" : "checkOffSaved");
      if (!res.enabled) $("aboutUpdateOpen").disabled = true;
    });
    document.querySelectorAll("#aboutLegalTabs .legal-tab").forEach((b) =>
      b.addEventListener("click", () => loadLegalTab(b.dataset.doc))
    );
    $("qrDialog").addEventListener("close", () => $("qrImage").removeAttribute("src"));
    // « Annuler » is a plain button, so Enter in a dialog never means cancel by accident.
    document.querySelectorAll("[data-close]").forEach((b) =>
      b.addEventListener("click", () => b.closest("dialog").close(b.dataset.close))
    );
  }

  async function start() {
    wire();
    setFunMode("morse");
    I18N.applyDom();
    const boot = await call("bootstrap");
    if (!boot) {
      $("loadingText").textContent = t("startFailed");
      return;
    }
    state.boot = boot;
    $("sideVersion").textContent = boot.version;
    $("hubVersion").textContent = String(boot.version || "").replace(/^v/i, "");
    I18N.setLang(boot.language);
    refreshTexts();
    if (!boot.legalAccepted) await showLegalGate();
    else showVaultGate("");
  }

  start();
})();
