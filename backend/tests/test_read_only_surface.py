from app.brokers.dhan.client import DhanReadOnlyClient


def test_dhan_client_exposes_only_profile_read():
    public_methods = {
        name
        for name, value in DhanReadOnlyClient.__dict__.items()
        if callable(value) and not name.startswith("_")
    }
    assert public_methods == {"get_profile"}
    forbidden = {"place_order", "modify_order", "cancel_order", "convert_position", "exit_all"}
    assert public_methods.isdisjoint(forbidden)
