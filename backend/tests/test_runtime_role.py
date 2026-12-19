from api.app import resolve_role


def test_default_is_all():
    assert resolve_role({}) == "all"


def test_vercel_forces_api_role():
    assert resolve_role({"VERCEL": "1"}) == "api"


def test_explicit_role_wins_over_platform_detection():
    assert resolve_role({"VERCEL": "1", "IBOTS_ROLE": "all"}) == "all"
    assert resolve_role({"IBOTS_ROLE": "API"}) == "api"
    assert resolve_role({"IBOTS_ROLE": "garbage"}) == "all"
