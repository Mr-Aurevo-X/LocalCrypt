# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""The bridge called by the web interface: what it exposes and what it never returns."""

from __future__ import annotations

import inspect
import json
from pathlib import Path

import pytest

from localcrypt import web_api
from localcrypt.clipboard import ClipboardGuard
from localcrypt.vault import SecureVault
from localcrypt.web_api import IDLE_LOCK_S, Api

MASTER = "motdepasse-maitre-long"

EXPOSED = {
    "accept_legal",
    "aes_decrypt_file",
    "aes_decrypt_text",
    "aes_encrypt_file",
    "aes_encrypt_text",
    "aes_new_key",
    "bootstrap",
    "copy_crypto_address",
    "copy_text",
    "fun_convert",
    "get_window_bounds",
    "key_export_plain",
    "key_import_file",
    "key_import_qr",
    "key_kit_export",
    "key_qr_image",
    "key_qr_save",
    "key_save_vault",
    "key_state",
    "legal_text",
    "list_crypto_donations",
    "open_keys_folder",
    "open_source",
    "open_support_url",
    "poly_apply",
    "quit",
    "reveal_last_export",
    "set_language",
    "set_window_bounds",
    "subst_apply",
    "touch",
    "update_check",
    "update_open",
    "update_set_enabled",
    "vault_change_password",
    "vault_create",
    "vault_delete",
    "vault_delete_migrated",
    "vault_import_file",
    "vault_list",
    "vault_load",
    "vault_lock",
    "vault_migrate",
    "vault_migrate_scan",
    "vault_unlock",
    "window_close",
    "window_minimize",
    "window_start_drag",
    "window_start_resize",
    "window_toggle_maximize",
}


class FakeDialogs:
    def __init__(self) -> None:
        self.open_queue: list[Path | None] = []
        self.save_queue: list[Path | None] = []

    def open_file(self, title, file_types, directory):
        return self.open_queue.pop(0)

    def save_file(self, title, filename, file_types, directory):
        return self.save_queue.pop(0)


class FakeClipboard:
    def __init__(self) -> None:
        self.text: str | None = None

    def set(self, text: str) -> None:
        self.text = text

    def get(self) -> str | None:
        return self.text


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr("localcrypt.paths.data_root", lambda: tmp_path)
    vault = SecureVault(tmp_path / "keys" / "coffre.localcrypt.vault")
    (tmp_path / "keys").mkdir()
    vault.create(MASTER, time_cost=1, memory_cost=8192, parallelism=1)
    vault.lock()
    dialogs = FakeDialogs()
    board = FakeClipboard()
    events: list[tuple[str, dict]] = []
    clock = Clock()
    api = Api(
        vault=vault,
        dialogs=dialogs,
        clipboard=ClipboardGuard(30, setter=board.set, getter=board.get),
        notify=lambda event, data: events.append((event, data)),
        clock=clock,
    )
    assert api.vault_unlock(MASTER)["ok"]
    return {"api": api, "dialogs": dialogs, "board": board, "events": events, "clock": clock, "tmp": tmp_path}


def _fast_passphrase_key(api: Api, name: str = "cle-test") -> None:
    # Same document as aes_new_key("passphrase"), with cheap Argon2id costs for the tests.
    from localcrypt import aes_crypto

    api._aes_doc = aes_crypto.make_passphrase_key_doc(
        name, aes_crypto.new_salt(), hint="indice", time_cost=1, memory_cost=8192, parallelism=1
    )


def test_only_the_intended_methods_are_exposed_to_javascript():
    api = Api(vault=SecureVault(Path("unused.vault")), dialogs=FakeDialogs())
    public = {name for name in dir(api) if not name.startswith("_")}
    assert public == EXPOSED
    for name in public:
        # pywebview also exposes the methods of public object attributes: there must be none.
        assert inspect.ismethod(getattr(api, name)), name


def test_raw_aes_key_material_never_reaches_the_interface(env):
    api: Api = env["api"]
    created = api.aes_new_key("raw", "cle-raw")
    assert created["ok"] and created["state"]["aes"] == {"name": "cle-raw", "kdf": "raw", "hint": "", "raw": True}
    secret = api._aes_doc["key"]
    saved = api.key_save_vault("aes")
    listed = api.vault_list()
    loaded = api.vault_load(listed["entries"][0]["id"])
    qr = api.key_qr_image("aes")
    for response in (created, api.key_state(), saved, listed, loaded, qr):
        assert secret not in json.dumps(response)
    assert qr["ok"] is False and "raw" in qr["error"]


def test_passphrase_key_salt_is_not_sent_but_its_qr_can_be_shown(env):
    api: Api = env["api"]
    assert api.aes_new_key("passphrase", "cle-partage", "mon indice")["ok"]
    salt = api._aes_doc["salt"]
    state = api.key_state()
    assert salt not in json.dumps(state)
    assert state["aes"] == {"name": "cle-partage", "kdf": "Argon2id", "hint": "mon indice", "raw": False}
    qr = api.key_qr_image("aes")
    assert qr["ok"] and qr["dataUrl"].startswith("data:image/png;base64,")


def test_aes_text_roundtrip_and_wrong_passphrase(env):
    api: Api = env["api"]
    _fast_passphrase_key(api)
    first = api.aes_encrypt_text("bonne passphrase", "message secret")
    second = api.aes_encrypt_text("bonne passphrase", "message secret")
    assert first["ok"] and "message secret" not in first["output"]
    assert json.loads(first["output"])["iv"] != json.loads(second["output"])["iv"]
    assert api.aes_decrypt_text("bonne passphrase", first["output"]) == {"ok": True, "output": "message secret"}
    wrong = api.aes_decrypt_text("mauvaise", first["output"])
    assert wrong["ok"] is False and "bonne passphrase" not in wrong["error"]
    assert api.aes_decrypt_text("bonne passphrase", "pas du json") == {"ok": False, "error": "JSON invalide."}
    assert api.aes_encrypt_text("", "x")["ok"] is False


def test_aes_file_roundtrip_through_the_dialogs(env):
    api: Api = env["api"]
    dialogs: FakeDialogs = env["dialogs"]
    tmp: Path = env["tmp"]
    _fast_passphrase_key(api)
    src = tmp / "note.txt"
    src.write_bytes(b"contenu du fichier")
    enc = tmp / "note.txt.localcrypt.enc"
    out = tmp / "note-out.txt"
    dialogs.open_queue, dialogs.save_queue = [src], [enc]
    assert api.aes_encrypt_file("bonne passphrase")["ok"]
    assert b"contenu du fichier" not in enc.read_bytes()
    dialogs.open_queue, dialogs.save_queue = [enc], [out]
    result = api.aes_decrypt_file("bonne passphrase")
    assert result["ok"] and result["original"] == "note.txt"
    assert out.read_bytes() == b"contenu du fichier"
    dialogs.open_queue = [None]
    assert api.aes_encrypt_file("bonne passphrase") == {"ok": True, "cancelled": True}


@pytest.mark.parametrize(
    ("mode", "extra"),
    [
        ("morse", {}),
        ("binary", {}),
        ("subst", {"map_text": "A=P;B=+;C=9;D=%"}),
        ("poly", {"keyword": "MOTCLEDEJEU"}),
    ],
)
def test_fun_encodings_roundtrip(env, mode, extra):
    api: Api = env["api"]
    encoded = api.fun_convert("encode", mode, "ABCD", **extra)
    assert encoded["ok"], encoded
    decoded = api.fun_convert("decode", mode, encoded["output"], **extra)
    assert decoded["ok"] and decoded["output"].replace(" ", "").upper() == "ABCD"


def test_fun_encoding_errors_are_returned_not_raised(env):
    api: Api = env["api"]
    assert api.fun_convert("encode", "subst", "abc", map_text="pas-de-egal")["ok"] is False
    assert api.fun_convert("encode", "poly", "abc", keyword="court")["ok"] is False
    assert api.fun_convert("encode", "rot13", "abc")["ok"] is False


def test_vault_entries_roundtrip_and_delete(env):
    api: Api = env["api"]
    assert api.key_save_vault("subst", "A=1;B=2")["ok"]
    assert api.key_save_vault("poly", "MOTCLEDEJEU")["ok"]
    entries = api.vault_list()["entries"]
    assert sorted(e["kind"] for e in entries) == ["poly", "subst"]
    api.subst_apply("A=Z")
    subst_id = next(e["id"] for e in entries if e["kind"] == "subst")
    loaded = api.vault_load(subst_id)
    assert loaded["kind"] == "subst" and loaded["state"]["subst"]["map"] == "A=1;B=2"
    assert api.vault_delete(subst_id)["ok"]
    assert [e["kind"] for e in api.vault_list()["entries"]] == ["poly"]


def test_vault_create_and_unlock_errors(tmp_path, monkeypatch):
    monkeypatch.setattr("localcrypt.paths.data_root", lambda: tmp_path)
    api = Api(vault=SecureVault(tmp_path / "v.vault"), dialogs=FakeDialogs())
    assert api.vault_create("motdepasse-1", "motdepasse-2") == {
        "ok": False,
        "error": "Les mots de passe ne correspondent pas.",
    }
    assert api.vault_create("court", "court")["ok"] is False
    assert api.vault_unlock("peu importe")["ok"] is False
    assert api.vault_list() == {"ok": False, "error": "Coffre verrouillé."}


def test_idle_lock_purges_keys_and_tells_the_interface(env):
    api: Api = env["api"]
    clock: Clock = env["clock"]
    api.aes_new_key("raw", "cle-raw")
    clock.now += IDLE_LOCK_S - 1
    assert api._idle_tick() is False
    api.touch()
    clock.now += IDLE_LOCK_S - 1
    assert api._idle_tick() is False
    clock.now += 1
    assert api._idle_tick() is True
    assert env["events"] == [("locked", {"reason": "idle"})]
    assert api.key_state()["aes"] is None
    assert api.vault_list()["ok"] is False


def test_copy_clears_the_clipboard_only_if_unchanged(env):
    api: Api = env["api"]
    board: FakeClipboard = env["board"]
    assert api.copy_text("texte copié") == {"ok": True, "clearAfter": 30}
    assert board.text == "texte copié"
    api._clipboard.clear_if_unchanged()
    assert board.text == ""
    api.copy_text("autre")
    board.text = "copié ailleurs par l'utilisateur"
    assert api._clipboard.clear_if_unchanged() is False
    assert board.text == "copié ailleurs par l'utilisateur"
    api._clipboard.cancel()


def test_plain_export_and_migration(env):
    api: Api = env["api"]
    dialogs: FakeDialogs = env["dialogs"]
    tmp: Path = env["tmp"]
    target = tmp / "export.localcrypt.json"
    dialogs.save_queue = [target]
    assert api.key_export_plain("subst", "A=1")["ok"]
    assert json.loads(target.read_text(encoding="utf-8"))["map"] == {"A": "1"}
    plain = tmp / "keys" / "mes-cles" / "ancienne.json"
    plain.parent.mkdir(parents=True, exist_ok=True)
    plain.write_text(target.read_text(encoding="utf-8"), encoding="utf-8")
    assert api.vault_migrate_scan()["count"] == 1
    assert api.vault_migrate() == {"ok": True, "count": 1, "skipped": []}
    assert api.vault_delete_migrated() == {"ok": True, "count": 1}
    assert not plain.exists()


def test_legal_documents_are_allowlisted():
    api = Api(vault=SecureVault(Path("unused.vault")), dialogs=FakeDialogs())
    terms = api.legal_text("terms.fr.md")
    assert terms["ok"] and terms["text"].strip()
    assert api.legal_text("../LICENSE") == {"ok": False, "error": "Document inconnu."}


def test_unexpected_errors_return_a_generic_message_and_log_nothing(env, monkeypatch, caplog):
    api: Api = env["api"]

    def boom(*_args, **_kwargs):
        raise RuntimeError("détail interne secret")

    monkeypatch.setattr(web_api.morse, "encode", boom)
    with caplog.at_level("DEBUG"):
        result = api.fun_convert("encode", "morse", "abc")
    assert result == {"ok": False, "error": "Erreur inattendue (RuntimeError)."}
    assert caplog.records == []


def test_donations_are_listed_from_the_catalogue():
    api = Api(vault=SecureVault(Path("unused.vault")), dialogs=FakeDialogs())
    symbols = {a["symbol"] for a in api.list_crypto_donations()["assets"]}
    assert {"BTC", "ETH", "XLM", "XRP", "SOL"} <= symbols


def test_donation_address_is_copied_by_the_host_from_the_catalogue(env, monkeypatch):
    from localcrypt import hub_update

    copied_text = []
    monkeypatch.setattr(hub_update.clipboard, "set_text", copied_text.append)
    api: Api = env["api"]
    xlm = next(a for a in hub_update.list_crypto_donations()["assets"] if a["id"] == "xlm")
    assert api.copy_crypto_address("xlm") == {"ok": True, "symbol": xlm["symbol"], "network": xlm["network"]}
    assert copied_text == [xlm["address"]]
    assert api.copy_crypto_address("nope") == {"ok": False, "error": "Copie impossible."}


def test_only_discord_can_be_opened_as_support_link():
    api = Api(vault=SecureVault(Path("unused.vault")), dialogs=FakeDialogs())
    assert api.open_support_url("https://example.com")["ok"] is False


def test_language_is_saved_and_errors_follow_it():
    from localcrypt.release_notice import suite_language

    api = Api(vault=SecureVault(Path("unused.vault")), dialogs=FakeDialogs())
    assert api.bootstrap()["language"] == "fr"
    assert api.legal_text("../LICENSE")["error"] == "Document inconnu."
    assert api.set_language("en") == {"ok": True, "language": "en"}
    assert suite_language() == "en"
    assert api.bootstrap()["language"] == "en"
    assert api.legal_text("../LICENSE")["error"] == "Unknown document."
    assert api.legal_text("localcrypt.en.md")["text"].startswith("# LocalCrypt: read this")
    assert api.set_language("de")["error"] == "Unknown language."
    assert Api(vault=SecureVault(Path("unused.vault")), dialogs=FakeDialogs()).bootstrap()["language"] == "en"


def test_file_dialogs_follow_the_language(env):
    api: Api = env["api"]
    seen = []
    env["dialogs"].open_file = lambda title, types, directory: seen.append((title, types))
    api.set_language("en")
    api.key_import_file("aes")
    assert seen == [("Load a key", ("LocalCrypt keys (*.json)", "All files (*.*)"))]


def test_case_sensitive_substitution_key_survives_apply_and_save(env):
    from localcrypt import substitute

    api: Api = env["api"]
    doc = substitute.key_document("casse", {"a": "1", "A": "2"}, case_sensitive=True)
    api._vault.upsert_key(doc, filename="casse.localcrypt.json")
    entry_id = api.vault_list()["entries"][0]["id"]
    shown = api.vault_load(entry_id)["state"]["subst"]["map"]
    assert api.subst_apply(shown)["ok"]
    assert api._subst_doc["caseSensitive"] is True
    assert api.fun_convert("encode", "subst", "aA", map_text=shown)["output"] == "12"
    assert api.key_save_vault("subst", shown)["ok"]
    saved = api._vault.get_entry(entry_id)["doc"]
    assert saved["caseSensitive"] is True and saved["map"] == {"a": "1", "A": "2"}


def test_substitution_table_text_keeps_separators_and_edge_spaces(env):
    from localcrypt import substitute

    api: Api = env["api"]
    mapping = {";": "=", "=": ";", "A": "x;y=z", "\\": "\\;", " ": "_", "B": " v ", "C": "\\"}
    api._vault.upsert_key(substitute.key_document("seps", mapping), filename="seps.localcrypt.json")
    entry_id = api.vault_list()["entries"][0]["id"]
    shown = api.vault_load(entry_id)["state"]["subst"]["map"]
    assert api.subst_apply(shown)["ok"]
    assert api._subst_doc["map"] == mapping
    assert api.key_save_vault("subst", shown)["ok"]
    assert api._vault.get_entry(entry_id)["doc"]["map"] == mapping


def test_substitution_table_text_typed_by_hand_still_parses(env):
    api: Api = env["api"]
    assert api.subst_apply("A=P; B=+ ;C=9;")["ok"]
    assert api._subst_doc["map"] == {"A": "P", "B": "+", "C": "9"}
    assert api.subst_apply("A=\\")["ok"] and api._subst_doc["map"] == {"A": "\\"}
    assert api.subst_apply("A=\\n;B=x")["ok"] and api._subst_doc["map"] == {"A": "\\n", "B": "x"}
    assert api.subst_apply("A=P;B")["ok"] is False


def test_substitution_and_substitution_plus_of_the_same_name_are_both_kept(env):
    api: Api = env["api"]
    api._subst_doc["name"] = "demo"
    api._poly_doc["name"] = "demo"
    assert api.key_save_vault("subst", "A=1;B=2")["ok"]
    assert api.key_save_vault("poly", "MOTCLEDEJEU")["ok"]
    entries = api.vault_list()["entries"]
    assert sorted(e["kind"] for e in entries) == ["poly", "subst"]
    assert api.key_save_vault("subst", "A=1;B=3")["ok"]
    assert len(api.vault_list()["entries"]) == 2


def test_two_aes_keys_with_the_proposed_name_are_both_kept_and_both_decrypt(env):
    api: Api = env["api"]
    texts = []
    for word in ("first", "second"):
        assert api.aes_new_key("raw", "cle-raw")["ok"]
        saved = api.key_save_vault("aes")
        assert saved["ok"]
        texts.append(api.aes_encrypt_text("", word)["output"])
        assert saved["renamed"] is (word == "second")
        again = api.key_save_vault("aes")  # saving twice adds nothing
        assert (again["filename"], again["renamed"]) == (saved["filename"], False)
    entries = api.vault_list()["entries"]
    assert [e["filename"] for e in entries] == ["cle-raw.localcrypt-aes.json", "cle-raw-2.localcrypt-aes.json"]
    assert saved["filename"] == "cle-raw-2.localcrypt-aes.json"
    assert saved["state"]["aes"]["name"] == "cle-raw-2"  # the screen shows the name it was saved under
    for entry, text, word in zip(entries, texts, ("first", "second")):
        assert api.vault_load(entry["id"])["ok"]
        assert api.aes_decrypt_text("", text)["output"] == word


def test_an_imported_key_never_replaces_one_of_the_vault(env):
    from localcrypt import aes_crypto

    api: Api = env["api"]
    files = []
    for folder in ("a", "b"):
        path = env["tmp"] / folder / "cle.localcrypt-aes.json"
        path.parent.mkdir()
        path.write_text(json.dumps(aes_crypto.make_raw_key_doc("cle", aes_crypto.generate_raw_key())), encoding="utf-8")
        files.append(path)
    names = []
    for path in files:
        env["dialogs"].open_queue.append(path)
        res = api.vault_import_file()
        names.append((res["name"], res["renamed"]))
    assert names == [("cle.localcrypt-aes.json", False), ("cle-2.localcrypt-aes.json", True)]
    assert len(api.vault_list()["entries"]) == 2


def test_migration_goes_on_after_a_bad_file_and_deletes_only_what_was_imported(env):
    api: Api = env["api"]
    folder = env["tmp"] / "keys" / "mes-cles"
    folder.mkdir(parents=True, exist_ok=True)
    good = folder / "a.json"
    good.write_text(json.dumps({"localcrypt": 1, "type": "substitution", "name": "a", "map": {"A": "1"}}), encoding="utf-8")
    broken = folder / "b.json"
    broken.write_text("{pas du json", encoding="utf-8")
    result = api.vault_migrate()
    assert result["ok"] and result["count"] == 1
    assert [s["name"] for s in result["skipped"]] == ["b.json"] and result["skipped"][0]["error"]
    assert [e["filename"] for e in api.vault_list()["entries"]] == ["a.json"]
    assert api.vault_delete_migrated() == {"ok": True, "count": 1}
    assert not good.exists() and broken.exists()


def test_master_password_can_be_changed_from_the_interface(env):
    api: Api = env["api"]
    assert api.key_save_vault("subst", "A=1;B=2")["ok"]
    new = "un-autre-mot-de-passe"
    assert api.vault_change_password(MASTER, new, "different") == {
        "ok": False,
        "error": "Les mots de passe ne correspondent pas.",
    }
    assert api.vault_change_password("pas-le-bon-mot-de-passe", new, new)["ok"] is False
    assert api.vault_change_password(MASTER, "court", "court")["ok"] is False
    assert api.vault_change_password(MASTER, new, new) == {"ok": True}
    api.vault_lock()
    assert api.vault_unlock(MASTER)["ok"] is False
    assert api.vault_unlock(new)["ok"] is True
    assert len(api.vault_list()["entries"]) == 1
    api.set_language("en")
    assert api.vault_change_password("x", new, "y")["error"] == "The passwords do not match."
    api.vault_lock()
    assert api.vault_change_password(new, new + "2", new + "2") == {"ok": False, "error": "Vault locked."}


def test_a_short_passphrase_still_decrypts_but_no_longer_encrypts(env, monkeypatch):
    api: Api = env["api"]
    _fast_passphrase_key(api)
    with monkeypatch.context() as before:
        before.setattr("localcrypt.web_api.MIN_MASTER_LEN", 1)
        old = api.aes_encrypt_text("pp", "ancien")
    assert api.aes_decrypt_text("pp", old["output"])["output"] == "ancien"
    for refused in (api.aes_encrypt_text("pp", "x"), api.aes_encrypt_file("123456789")):
        assert refused["ok"] is False and "minimum 10" in refused["error"]


def test_share_kit_leaves_an_existing_folder_alone(tmp_path):
    from localcrypt.share_kit import export_share_kit, kit_has_expected_members

    mine = tmp_path / "kit.kit_tmp"
    mine.mkdir()
    (mine / "note.txt").write_text("à moi", encoding="utf-8")
    export_share_kit(tmp_path / "kit.zip", {"kdf": "raw", "name": "x"}, key_filename="x.localcrypt-aes.json")
    assert kit_has_expected_members(tmp_path / "kit.zip")
    assert [p.name for p in mine.iterdir()] == ["note.txt"]
    assert {p.name for p in tmp_path.iterdir()} == {"kit.kit_tmp", "kit.zip"}
