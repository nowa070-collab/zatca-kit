from zatca_kit import FatooraConfig


def test_fatoora_config_from_environment(monkeypatch):
    monkeypatch.setenv("ZATCA_BASE_URL", "https://sandbox.zatca.gov.sa")
    monkeypatch.setenv("ZATCA_USERNAME", "sandbox-user")
    monkeypatch.setenv("ZATCA_PASSWORD", "sandbox-password")
    monkeypatch.setenv("ZATCA_API_VERSION", "V2")

    config = FatooraConfig.from_env()

    assert config.base_url == "https://sandbox.zatca.gov.sa"
    assert config.url(config.reporting_path).endswith("/V2/invoices/reporting/single")
    assert config.url(config.clearance_path).endswith("/V2/invoices/clearance/single")
