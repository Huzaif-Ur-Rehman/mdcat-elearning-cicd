"""Integration tests: start the real Flask app over HTTP."""
import threading, time, pytest, requests
from werkzeug.serving import make_server
from app.main import create_app


@pytest.fixture(scope="module")
def base_url():
    server = make_server("127.0.0.1", 0, create_app())   # port 0 = any free port
    port = server.server_port
    t = threading.Thread(target=server.serve_forever,
                         kwargs={"poll_interval": 0.01}, daemon=True)
    t.start()                                            # socket already listening
    yield f"http://127.0.0.1:{port}"
    server.shutdown()
    t.join()


def test_health(base_url):
    assert requests.get(base_url + "/health").json()["status"] == "ok"


def test_register_over_http(base_url):
    r = requests.post(base_url + "/api/register", json=dict(
        name="Sara Ahmed", email="sara@example.com", phone="03111234567",
        fsc_marks=1000, age=19))
    assert r.status_code == 201


def test_register_bad_input_400(base_url):
    assert requests.post(base_url + "/api/register", json={}).status_code == 400


def test_fee_endpoint(base_url):
    assert requests.get(base_url + "/api/fee?plan=basic").json()["amount"] == 5000


def test_quiz_endpoint(base_url):
    r = requests.get(base_url + "/api/quiz?subjects=biology&n=2")
    assert len(r.json()["questions"]) == 2


@pytest.mark.parametrize("body", ["[1, 2]", '"hello"', "42"])
def test_register_non_object_json_is_400(base_url, body):
    r = requests.post(base_url + "/api/register", data=body,
                      headers={"Content-Type": "application/json"})
    assert r.status_code == 400


def test_fee_non_numeric_is_400(base_url):
    assert requests.get(base_url + "/api/fee?plan=basic&discount=abc").status_code == 400
