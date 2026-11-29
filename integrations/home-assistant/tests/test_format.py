import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("gp_ha_format", Path(__file__).resolve().parents[1] / "custom_components/gridpin/format.py")
fmt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fmt)


def test_the_url_and_the_state_of_an_answer():
    assert fmt.reverse_url("http://127.0.0.1:8080/", 43.73, 7.42) == "http://127.0.0.1:8080/v1/reverse?lat=43.730000&lon=7.420000&k=1"
    state, attrs = fmt.state_of({"results": [{"housenumber": "27", "street": "Boulevard des Moulins", "postcode": "98000",
                                              "commune": "Monaco", "distance_m": 4.2, "match_level": "PointAddress", "lat": 1, "lon": 2}]})
    assert state == "27 Boulevard des Moulins, 98000 Monaco"
    assert attrs["distance_m"] == 4.2
    assert fmt.state_of({"results": []}) == (None, {})


def test_an_answer_without_a_word_is_no_state():
    assert fmt.state_of({"results": [{"lat": 1, "lon": 2, "distance_m": 3}]})[0] is None
    assert fmt.state_of({"results": [{"commune": "Monaco"}]})[0] == "Monaco"


def test_the_server_address_of_the_form():
    assert fmt.server_url(" http://192.168.1.5:8080/ ") == "http://192.168.1.5:8080"
    assert fmt.server_url("https://geo.lan/gridpin") == "https://geo.lan/gridpin"
    for bad in ("", "192.168.1.5:8080", "ftp://geo.lan", "http://", "http://geo.lan:port", "http://geo.lan/?a=1",
                "http://geo.lan/#x", "http://[geo"):
        assert fmt.server_url(bad) is None, bad


class State:
    def __init__(self, **attributes):
        self.attributes = attributes


def test_the_point_of_a_tracker():
    assert fmt.point_of(State(latitude=43.7, longitude=7)) == (43.7, 7)
    for none in (None, State(), State(latitude=43.7), State(latitude="43.7", longitude=7.4), State(latitude=True, longitude=7.4),
                 State(latitude=float("nan"), longitude=7.4), State(latitude=None, longitude=None)):
        assert fmt.point_of(none) is None
