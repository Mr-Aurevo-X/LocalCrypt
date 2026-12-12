/* SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Mr-Aurevo-X
 * Copied from Dashboard (ui/support-crypto.js, same author) for LocalCrypt.
 * Changes: no addresses in this file and no clipboard fallback (the host lists and
 * copies them from localcrypt/crypto_donations.json); nodes built with DOM calls;
 * the copy message repeats the network. */
(function (global) {
  "use strict";

  const NOTE_LABELS = {
    fr: {
      same_as_eth: "même adresse qu’ETH",
      same_as_sol: "même adresse que SOL",
      no_destination_tag: "pas de destination tag",
    },
    en: {
      same_as_eth: "same address as ETH",
      same_as_sol: "same address as SOL",
      no_destination_tag: "no destination tag",
    },
  };

  const I18N = {
    fr: {
      title: "Dons crypto",
      blurb:
        "Dons volontaires : ce n’est pas un prix de licence, ils n’achètent ni support, ni mise à jour, ni droit. Une transaction crypto est irréversible : aucun remboursement. Vérifie l’adresse et le réseau avant d’envoyer, et copie l’adresse depuis ce tableau, jamais depuis une capture d’écran.",
      asset: "Actif",
      network: "Réseau",
      address: "Adresse",
      copy: "Copier",
      close: "Fermer",
      copied: "Adresse {symbol} copiée (réseau : {network}). Vérifie l’adresse et le réseau avant d’envoyer.",
      fail: "Copie impossible.",
      empty: "Aucune adresse disponible.",
      btn: "Dons crypto",
    },
    en: {
      title: "Crypto tips",
      blurb:
        "Voluntary donations: not a license fee, they buy no support, no update and no right. Crypto transactions cannot be reversed: no refund. Check the address and the network before you send, and copy the address from this table, never from a screenshot.",
      asset: "Asset",
      network: "Network",
      address: "Address",
      copy: "Copy",
      close: "Close",
      copied: "{symbol} address copied (network: {network}). Check the address and the network before you send.",
      fail: "Could not copy.",
      empty: "No addresses available.",
      btn: "Crypto tips",
    },
  };

  function lang() {
    const html = (document.documentElement.lang || "fr").toLowerCase();
    return html.startsWith("en") ? "en" : "fr";
  }

  function t(key, vars) {
    let text = (I18N[lang()] || I18N.fr)[key] || key;
    for (const [name, value] of Object.entries(vars || {})) text = text.split("{" + name + "}").join(String(value));
    return text;
  }

  function noteLabel(note) {
    if (!note) return "";
    return (NOTE_LABELS[lang()] || NOTE_LABELS.fr)[note] || note;
  }

  async function ensureApi() {
    if (global.pywebview && global.pywebview.api) return global.pywebview.api;
    return new Promise((resolve) => {
      let tries = 0;
      const tick = () => {
        if (global.pywebview && global.pywebview.api) {
          resolve(global.pywebview.api);
          return;
        }
        if (++tries > 40) {
          resolve(null);
          return;
        }
        setTimeout(tick, 50);
      };
      tick();
    });
  }

  async function fetchAssets() {
    try {
      const api = await ensureApi();
      if (api && typeof api.list_crypto_donations === "function") {
        const res = await api.list_crypto_donations();
        if (res && res.ok && Array.isArray(res.assets)) return res.assets;
      }
    } catch (_) {}
    return [];
  }

  // Copy through the host only: it reads the address from its own list, never from the page.
  async function copyAsset(id) {
    try {
      const api = await ensureApi();
      if (api && typeof api.copy_crypto_address === "function") {
        const res = await api.copy_crypto_address(id);
        if (res && res.ok) return res;
      }
    } catch (_) {}
    return null;
  }

  function el(tag, attrs, children) {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(attrs || {})) node.setAttribute(name, value);
    for (const child of children || []) node.appendChild(child);
    return node;
  }

  function ensureDialog() {
    let dlg = document.getElementById("cryptoDialog");
    if (dlg) return dlg;
    const head = el("tr", {}, [
      el("th", { id: "cryptoThAsset" }), el("th", { id: "cryptoThNet" }),
      el("th", { id: "cryptoThAddr" }), el("th"),
    ]);
    const card = el("div", { class: "crypto-card" }, [
      el("h3", { id: "cryptoTitle" }),
      el("p", { class: "crypto-note", id: "cryptoBlurb" }),
      el("div", { class: "crypto-table-wrap" }, [
        el("table", { class: "crypto-table" }, [el("thead", {}, [head]), el("tbody", { id: "cryptoTbody" })]),
      ]),
      el("p", { class: "crypto-toast", id: "cryptoToast", "aria-live": "polite" }),
      el("div", { class: "crypto-actions" }, [el("button", { type: "button", class: "btn", id: "cryptoClose" })]),
    ]);
    dlg = el("dialog", { id: "cryptoDialog", class: "crypto-dialog" }, [card]);
    document.body.appendChild(dlg);
    dlg.querySelector("#cryptoClose")?.addEventListener("click", () => {
      if (typeof dlg.close === "function") dlg.close();
    });
    dlg.addEventListener("click", (ev) => {
      if (ev.target === dlg && typeof dlg.close === "function") dlg.close();
    });
    return dlg;
  }

  function applyLabels(dlg) {
    const set = (id, val) => {
      const el = dlg.querySelector("#" + id);
      if (el) el.textContent = val;
    };
    set("cryptoTitle", t("title"));
    set("cryptoBlurb", t("blurb"));
    set("cryptoThAsset", t("asset"));
    set("cryptoThNet", t("network"));
    set("cryptoThAddr", t("address"));
    set("cryptoClose", t("close"));
  }

  function renderRows(tbody, assets, toast) {
    tbody.replaceChildren();
    if (!assets.length) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 4;
      td.textContent = t("empty");
      tr.appendChild(td);
      tbody.appendChild(tr);
      return;
    }
    assets.forEach((row) => {
      const tr = document.createElement("tr");
      const tdMeta = document.createElement("td");
      const strong = document.createElement("strong");
      strong.textContent = (row.symbol || row.id || "").toString();
      const name = document.createElement("span");
      name.textContent = (row.name || "").toString();
      tdMeta.appendChild(el("div", { class: "crypto-meta" }, [strong, name]));
      const note = noteLabel(row.note);
      if (note) {
        const n = document.createElement("span");
        n.className = "crypto-note-inline";
        n.textContent = note;
        tdMeta.querySelector(".crypto-meta").appendChild(n);
      }
      const tdNet = document.createElement("td");
      tdNet.textContent = (row.network || "").toString();
      const tdAddr = document.createElement("td");
      tdAddr.className = "crypto-addr";
      tdAddr.textContent = (row.address || "").toString();
      const tdAct = document.createElement("td");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "crypto-copy-btn";
      btn.textContent = t("copy");
      btn.addEventListener("click", async () => {
        const res = await copyAsset(row.id);
        const vars = { symbol: (res && res.symbol) || row.symbol || "", network: (res && res.network) || row.network || "" };
        if (toast) toast.textContent = res ? t("copied", vars) : t("fail");
      });
      tdAct.appendChild(btn);
      tr.appendChild(tdMeta);
      tr.appendChild(tdNet);
      tr.appendChild(tdAddr);
      tr.appendChild(tdAct);
      tbody.appendChild(tr);
    });
  }

  async function open() {
    const dlg = ensureDialog();
    applyLabels(dlg);
    const tbody = dlg.querySelector("#cryptoTbody");
    const toast = dlg.querySelector("#cryptoToast");
    if (toast) toast.textContent = "";
    const assets = await fetchAssets();
    if (tbody) renderRows(tbody, assets, toast);
    if (typeof dlg.showModal === "function") dlg.showModal();
    else dlg.setAttribute("open", "");
    dlg.querySelector("#cryptoClose")?.focus();
  }

  function wireSupportStrip(root) {
    const host = root || document;
    host.querySelectorAll(".hub-support").forEach((el) => {
      if (el.dataset.cryptoWired === "1") return;
      el.dataset.cryptoWired = "1";
      el.addEventListener("click", async (ev) => {
        const btn = ev.target.closest("[data-support]");
        if (!btn) return;
        const kind = (btn.dataset.support || "").toLowerCase();
        if (kind === "crypto") {
          ev.preventDefault();
          ev.stopPropagation();
          await open();
          return;
        }
        if (kind === "discord") {
          try {
            const api = await ensureApi();
            if (api && typeof api.open_support_url === "function") {
              await api.open_support_url("discord");
              return;
            }
          } catch (_) {}
        }
      });
    });
    host.querySelectorAll('[data-support="crypto"]').forEach((btn) => {
      if (!btn.textContent || /paypal|revolut/i.test(btn.textContent)) {
        btn.textContent = t("btn");
      }
      btn.setAttribute("title", t("btn"));
    });
  }

  global.MrAurevoXCrypto = {
    open: open,
    wire: wireSupportStrip,
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => wireSupportStrip());
  } else {
    wireSupportStrip();
  }
})(typeof window !== "undefined" ? window : globalThis);
