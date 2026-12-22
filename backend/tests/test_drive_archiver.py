import base64
import json

from scripts import drive_archiver


def test_service_account_accepts_raw_json_and_legacy_base64(monkeypatch):
    payload = {"type": "service_account", "client_email": "archiver@example.test"}
    raw = json.dumps(payload)

    monkeypatch.setattr(drive_archiver, "SERVICE_ACCOUNT_FILE", "")
    monkeypatch.setattr(drive_archiver, "SERVICE_ACCOUNT_JSON", raw)
    assert drive_archiver._load_service_account_info() == payload

    monkeypatch.setattr(
        drive_archiver, "SERVICE_ACCOUNT_JSON", base64.b64encode(raw.encode()).decode()
    )
    assert drive_archiver._load_service_account_info() == payload


def test_service_account_loads_mounted_file(monkeypatch, tmp_path):
    payload = {"type": "service_account", "client_email": "archiver@example.test"}
    key_file = tmp_path / "service-account.json"
    key_file.write_text(json.dumps(payload), encoding="utf-8")

    monkeypatch.setattr(drive_archiver, "SERVICE_ACCOUNT_FILE", str(key_file))
    monkeypatch.setattr(drive_archiver, "SERVICE_ACCOUNT_JSON", "")
    assert drive_archiver._load_service_account_info() == payload


def test_archive_keeps_source_if_it_changes_during_upload(monkeypatch, tmp_path):
    source = tmp_path / "scanner.log"
    source.write_text("before upload", encoding="utf-8")
    monkeypatch.setattr(drive_archiver, "DATA_DIR", tmp_path)
    monkeypatch.setattr(drive_archiver, "FOLDER_ID", "test-folder")

    def upload_with_concurrent_write(_service, _archive_path):
        with source.open("a", encoding="utf-8") as log_file:
            log_file.write(" during upload")
        return "drive-file-id"

    monkeypatch.setattr(drive_archiver, "_upload_to_drive", upload_with_concurrent_write)

    archived = drive_archiver._archive_and_upload(object(), [source])

    assert archived == 0
    assert source.read_text(encoding="utf-8") == "before upload during upload"
