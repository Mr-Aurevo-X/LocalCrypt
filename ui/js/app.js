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
      res = { ok: false, error: "Le programme n'a pas répondu." };
    }
    if (!res || res.ok === false) {
      setStatus((res && res.error) || "Erreur.", true);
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

  function setStatus(text, isError) {
    const el = $("status");
    el.textContent = text;
    el.classList.toggle("error", Boolean(isError));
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
    $("confirmYes").textContent = yesLabel || "Continuer";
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
    const terms = await call("legal_text", "terms.fr.md");
    const note = await call("legal_text", "localcrypt.fr.md");
    renderLegal($("legalGateText"), (terms ? terms.text : "") + "\n\n---\n\n" + (note ? note.text : ""));
  }

  function showVaultGate(reason) {
    const create = !state.boot.vaultExists;
    $("vaultTitle").textContent = create ? "Créer le coffre sécurisé" : "Déverrouiller le coffre";
    $("vaultIntro").textContent = create
      ? "Toutes vos clés y seront chiffrées au repos (AES-256-GCM, Argon2id)."
      : reason === "idle"
        ? "Coffre verrouillé après " + state.boot.idleLockMinutes + " min d'inactivité. Les clés ne sont plus en mémoire."
        : reason === "user"
          ? "Coffre verrouillé. Les clés ne sont plus en mémoire."
          : "Toutes vos clés sont protégées au repos.";
    $("vaultPwLabel").textContent = create
      ? "Mot de passe maître (" + state.boot.minMasterLen + " caractères minimum)"
      : "Mot de passe maître";
    $("vaultConfirmRow").hidden = !create;
    $("vaultSubmit").textContent = create ? "Créer le coffre" : "Déverrouiller";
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
      $("vaultSubmit").textContent = create ? "Création…" : "Déverrouillage…";
      const api = await hostApi();
      try {
        return create ? await api.vault_create(pw, $("vaultConfirm").value) : await api.vault_unlock(pw);
      } catch (_) {
        return { ok: false, error: "Le programme n'a pas répondu." };
      }
    });
    $("vaultPw").value = "";
    $("vaultConfirm").value = "";
    if (!res || !res.ok) {
      $("vaultSubmit").textContent = create ? "Créer le coffre" : "Déverrouiller";
      $("vaultError").textContent = (res && res.error) || "Erreur.";
      $("vaultPw").focus();
      return;
    }
    state.boot.vaultExists = true;
    await enterApp(create ? "Coffre créé — " + res.vaultFile : "Coffre déverrouillé — " + res.vaultFile);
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

  function applyState(s) {
    if (!s) return;
    const aes = s.aes;
    const label = $("aesKeyLabel");
    if (!aes) {
      label.textContent = "Aucune clé AES chargée";
      label.classList.remove("loaded");
    } else {
      const kind = aes.raw ? "clé raw — le secret est dans le fichier / QR" : "Argon2id — saisissez la passphrase";
      label.textContent = "« " + aes.name + " » · " + kind + (aes.hint ? " · indice : " + aes.hint : "");
      label.classList.add("loaded");
    }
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
      tag.textContent = entry.kind === "aes" ? "AES" : "non sûr";
      const load = document.createElement("button");
      load.type = "button";
      load.className = "btn small";
      load.textContent = "Charger";
      load.addEventListener("click", () => loadFromVault(entry.id));
      const del = document.createElement("button");
      del.type = "button";
      del.className = "btn small danger";
      del.textContent = "Supprimer";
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
      setStatus("Clé AES chargée depuis le coffre");
    } else {
      goTo("fun");
      setFunMode(res.kind);
      setStatus(res.kind === "subst" ? "Clé substitution chargée depuis le coffre" : "Clé Substitution+ chargée depuis le coffre");
    }
  }

  async function deleteFromVault(id, label) {
    if (!(await confirmBox("Coffre", "Supprimer cette clé du coffre ?\n\n" + label, "Supprimer"))) return;
    if (await call("vault_delete", id)) {
      setStatus("Clé supprimée du coffre");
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

  async function afterExport(res, what) {
    if (!res || res.cancelled) return;
    setStatus(what + " : " + res.path);
    if (await confirmBox("LocalCrypt", what + " :\n" + res.path + "\n\nOuvrir le dossier ?", "Ouvrir le dossier")) {
      call("reveal_last_export");
    }
  }

  const RAW_SHARE_WARNING =
    "Ce fichier contiendra le secret de la clé raw : quiconque l'obtient peut déchiffrer vos données.\n" +
    "Ne le partagez que par un canal sûr et ne le photographiez pas en public.\n\nContinuer ?";

  async function keyAction(action, kind, button) {
    await busy(button, async () => {
      if (action === "import-file" || action === "import-qr") {
        const res = await call(action === "import-file" ? "key_import_file" : "key_import_qr", kind);
        if (!res || res.cancelled) return;
        applyState(res.state);
        setStatus(
          (kind === "aes" ? "Clé AES chargée" : kind === "subst" ? "Clé substitution chargée" : "Clé Substitution+ chargée") +
            (res.name ? " : " + res.name : "") +
            (res.rawSecret ? " — attention, cette clé raw contient le secret" : "")
        );
        return;
      }
      if (!(await applyFunField(kind))) return;
      if (action === "save-vault") {
        const res = await call("key_save_vault", kind, funFieldValue(kind));
        if (!res) return;
        applyState(res.state);
        setStatus("Enregistré dans le coffre : " + res.filename);
        refreshKeyCount();
      } else if (action === "export-plain") {
        const extra = kind === "aes" && (await aesIsRaw()) ? "\n\nCette clé raw contient le secret." : "";
        const ok = await confirmBox(
          "Export en clair",
          "« Exporter en clair » crée un fichier JSON lisible hors du coffre (pour un partage USB ou un autre PC)." +
            extra +
            "\n\nContinuer ?"
        );
        if (ok) await afterExport(await call("key_export_plain", kind, funFieldValue(kind)), "Fichier exporté");
      } else if (action === "show-qr") {
        const res = await call("key_qr_image", kind);
        if (!res) return;
        $("qrTitle").textContent = "QR de la clé « " + res.name + " »";
        $("qrImage").src = res.dataUrl;
        $("qrDialog").showModal();
      } else if (action === "save-qr" || action === "kit") {
        if (kind === "aes" && (await aesIsRaw()) && !(await confirmBox("Clé raw", RAW_SHARE_WARNING))) return;
        const res = await call(action === "save-qr" ? "key_qr_save" : "key_kit_export", kind);
        await afterExport(res, action === "save-qr" ? "QR enregistré" : "Kit exporté");
      }
    });
  }

  // ----- AES -----

  async function newAesKey(raw) {
    if (raw) {
      const ok = await confirmBox(
        "Nouvelle clé raw",
        "Une clé raw contient le secret dans le fichier et le QR : quiconque obtient le fichier peut déchiffrer.\n" +
          "Une clé à passphrase (Argon2id) est préférable pour partager.\n\nContinuer ?"
      );
      if (!ok) return;
    }
    const answer = await keyNameBox(
      raw ? "Nouvelle clé raw" : "Nouvelle clé (passphrase)",
      raw
        ? "Clé AES-256 aléatoire de 32 octets."
        : "La passphrase n'est jamais enregistrée : elle sera demandée à chaque chiffrement.\nPassphrase perdue = données perdues.",
      raw ? "cle-raw" : "cle-partage",
      !raw
    );
    if (!answer) return;
    const res = await call("aes_new_key", raw ? "raw" : "passphrase", answer.name, answer.hint);
    if (!res) return;
    applyState(res.state);
    setStatus("Nouvelle clé AES créée — « Enregistrer dans le coffre » pour la retrouver dans Mes clés");
  }

  async function aesText(encrypt, button) {
    await busy(button, async () => {
      setStatus(encrypt ? "Chiffrement…" : "Déchiffrement…");
      const pass = $("aesPassphrase").value;
      const res = encrypt
        ? await call("aes_encrypt_text", pass, $("aesPlain").value)
        : await call("aes_decrypt_text", pass, $("aesCipher").value);
      if (!res) return;
      $(encrypt ? "aesCipher" : "aesPlain").value = res.output;
      setStatus(encrypt ? "Texte chiffré (AES-GCM)" : "Texte déchiffré (AES-GCM)");
    });
  }

  async function aesFile(encrypt, button) {
    await busy(button, async () => {
      const res = await call(encrypt ? "aes_encrypt_file" : "aes_decrypt_file", $("aesPassphrase").value);
      if (!res || res.cancelled) return;
      setStatus(encrypt ? "Fichier chiffré → " + res.name : "Fichier déchiffré (" + res.original + ") → " + res.name);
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
      const label = { morse: "Morse", binary: "Binaire", subst: "Substitution", poly: "Substitution+" }[state.funMode];
      setStatus((encode ? "Encodé" : "Décodé") + " (" + label + ") — codage non sûr");
    });
  }

  // ----- vault page -----

  async function migrate(button) {
    await busy(button, async () => {
      const scan = await call("vault_migrate_scan");
      if (!scan) return;
      if (!scan.count) {
        setStatus("Aucun fichier JSON dans " + scan.folder);
        return;
      }
      const ok = await confirmBox(
        "Coffre",
        "Importer " + scan.count + " fichier(s) de mes-cles/ dans le coffre chiffré ?\n" +
          "Vous pourrez ensuite supprimer les fichiers JSON en clair."
      );
      if (!ok) return;
      const res = await call("vault_migrate");
      if (!res) return;
      refreshKeyList();
      setStatus("Migration : " + res.count + " clé(s) dans le coffre");
      if (await confirmBox("Coffre", res.count + " clé(s) importée(s).\nSupprimer les fichiers JSON en clair de mes-cles/ ?", "Supprimer")) {
        const del = await call("vault_delete_migrated");
        if (del) setStatus("Migration : " + res.count + " clé(s) dans le coffre, " + del.count + " fichier(s) en clair supprimé(s)");
      }
    });
  }

  // ----- updates, about, donations -----

  async function checkUpdates(fromAbout) {
    if (fromAbout) $("aboutUpdateText").textContent = "Vérification en cours…";
    const res = await call("update_check");
    if (!res) {
      if (fromAbout) $("aboutUpdateText").textContent = "Vérification impossible.";
      return;
    }
    state.updateUrl = res.updateAvailable ? res.releaseUrl : "";
    $("aboutUpdateText").textContent = res.message;
    $("aboutUpdateOpen").disabled = !state.updateUrl;
    if (res.updateAvailable && res.releaseUrl) {
      $("updateText").textContent = "Nouvelle version disponible : " + (res.latest || res.message);
      $("updateBanner").hidden = false;
    }
  }

  async function loadLegalTab(doc) {
    document.querySelectorAll("#aboutLegalTabs .legal-tab").forEach((t) => t.classList.toggle("active", t.dataset.doc === doc));
    const res = await call("legal_text", doc);
    renderLegal($("aboutLegalBody"), res ? res.text : "");
    $("aboutLegalBody").scrollTop = 0;
  }

  function openAbout() {
    state.aboutClicks = 0;
    $("aboutTitle").textContent = state.boot.appName + " " + state.boot.version;
    $("aboutVersion").textContent = state.boot.version + " · conditions v" + state.boot.legalVersion;
    $("aboutSource").textContent = state.boot.sourceUrl;
    $("aboutUpdateToggle").checked = state.boot.updateCheck;
    $("aboutUpdateOpen").disabled = !state.updateUrl;
    loadLegalTab("terms.fr.md");
    $("aboutDialog").showModal();
    if (state.boot.updateCheck) checkUpdates(true);
    else $("aboutUpdateText").textContent = "Vérification désactivée.";
  }

  function onAboutTitleClick() {
    state.aboutClicks += 1;
    if (state.aboutClicks === 5) {
      $("aboutTitle").textContent =
        state.boot.appName + " " + state.boot.version + " · crafted by Mr-Aurevo-X (" + state.boot.buildOrigin + ")";
    }
  }

  async function openDonations() {
    const res = await call("donations");
    const body = $("donateRows");
    body.replaceChildren();
    $("donateStatus").textContent = "";
    for (const asset of res ? res.assets : []) {
      const tr = document.createElement("tr");
      const sym = document.createElement("td");
      sym.textContent = asset.symbol;
      const net = document.createElement("td");
      net.textContent = asset.network;
      const addr = document.createElement("td");
      addr.className = "addr";
      addr.textContent = asset.address;
      const act = document.createElement("td");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn small";
      btn.textContent = "Copier";
      btn.addEventListener("click", async () => {
        const copied = await call("copy_donation", asset.id);
        if (copied) {
          $("donateStatus").textContent =
            "Adresse " + asset.symbol + " copiée (réseau : " + asset.network + "). " +
            "Vérifiez l'adresse et le réseau avant d'envoyer : une transaction est irréversible.";
        }
      });
      act.append(btn);
      tr.append(sym, net, addr, act);
      body.append(tr);
    }
    $("donateDialog").showModal();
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
        if (res) setStatus("Copié — le presse-papiers sera effacé dans " + res.clearAfter + " s");
      })
    );

    $("btnLock").addEventListener("click", async () => {
      if (await call("vault_lock")) onLocked("user");
    });
    $("btnAbout").addEventListener("click", openAbout);
    $("btnDonate").addEventListener("click", openDonations);
    $("btnDiscord").addEventListener("click", () => call("open_discord"));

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
      setStatus("Session AES verrouillée (passphrase et texte oubliés)");
    });

    $("funEncode").addEventListener("click", (e) => funConvert("encode", e.currentTarget));
    $("funDecode").addEventListener("click", (e) => funConvert("decode", e.currentTarget));
    $("substApply").addEventListener("click", async () => {
      if (await applyFunField("subst")) setStatus("Table de substitution appliquée");
    });
    $("polyApply").addEventListener("click", async () => {
      if (await applyFunField("poly")) setStatus("Mot-clé Substitution+ appliqué");
    });

    $("keysRefresh").addEventListener("click", refreshKeyList);
    $("keysImport").addEventListener("click", async (e) => {
      const res = await busy(e.currentTarget, () => call("vault_import_file"));
      if (res && !res.cancelled) {
        setStatus("Importé dans le coffre : " + res.name);
        refreshKeyList();
      }
    });
    $("keysMigrate").addEventListener("click", (e) => migrate(e.currentTarget));
    $("keysOpenFolder").addEventListener("click", async () => {
      const res = await call("open_keys_folder");
      if (res) setStatus("Dossier ouvert : " + res.path);
    });

    $("updateOpen").addEventListener("click", () => state.updateUrl && call("update_open", state.updateUrl));
    $("updateDismiss").addEventListener("click", () => ($("updateBanner").hidden = true));
    $("aboutTitle").addEventListener("click", onAboutTitleClick);
    $("aboutOpenSource").addEventListener("click", () => call("open_source"));
    $("aboutDiscord").addEventListener("click", () => call("open_discord"));
    $("aboutDonate").addEventListener("click", openDonations);
    $("aboutUpdateCheck").addEventListener("click", () => {
      if (state.boot.updateCheck) checkUpdates(true);
      else $("aboutUpdateText").textContent = "Vérification désactivée.";
    });
    $("aboutUpdateOpen").addEventListener("click", () => state.updateUrl && call("update_open", state.updateUrl));
    $("aboutUpdateToggle").addEventListener("change", async (e) => {
      const res = await call("update_set_enabled", e.currentTarget.checked);
      if (!res) return;
      state.boot.updateCheck = res.enabled;
      $("aboutUpdateText").textContent = res.enabled
        ? "Vérification réactivée — cliquez « Vérifier maintenant »."
        : "Vérification désactivée (préférence enregistrée).";
      if (!res.enabled) $("aboutUpdateOpen").disabled = true;
    });
    document.querySelectorAll("#aboutLegalTabs .legal-tab").forEach((t) =>
      t.addEventListener("click", () => loadLegalTab(t.dataset.doc))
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
    const boot = await call("bootstrap");
    if (!boot) {
      $("gateLoading").querySelector("p").textContent = "Démarrage impossible.";
      return;
    }
    state.boot = boot;
    $("idleMinutes").textContent = String(boot.idleLockMinutes);
    if (!boot.legalAccepted) await showLegalGate();
    else showVaultGate("");
  }

  start();
})();
