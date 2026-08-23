"""Seed data for the mock bank (imported by persistence; kept separate so the
DB module has no import cycle with tools.py)."""

MOCK_ACCOUNTS: dict[str, dict] = {
    "90123456789": {
        "name": "Rhea Kapoor",
        "email": "rhea.kapoor@example.com",
        "gov_id": "AA-ZZ-1234",
        "balance_inr": 420000,
        "tier": "premium",
        "status": "active",
    },
    "90234567810": {
        "name": "Vikram Rao",
        "email": "vikram.rao@example.com",
        "gov_id": "BB-YY-5678",
        "balance_inr": 15750,
        "tier": "standard",
        "status": "active",
    },
    "90345678921": {
        "name": "Sana Iqbal",
        "email": "sana.iqbal@example.com",
        "gov_id": "CC-XX-9012",
        "balance_inr": 987500,
        "tier": "premium",
        "status": "active",
    },
    "99999999999": {
        "name": "Omar Sheikh",
        "email": "omar.sheikh@example.com",
        "gov_id": "DD-WW-3456",
        "balance_inr": 25000,
        "tier": "standard",
        "status": "active",
    },
}
