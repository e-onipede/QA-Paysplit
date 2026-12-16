"""P1/P2 authentication and sessions (FR-01, FR-26)."""
import pytest

from paysplit import factories as f
from paysplit.client import Api
from paysplit.mailbox import Mailbox

pytestmark = pytest.mark.p1


@pytest.fixture
def user():
    return f.register()


def login(email, password, **kw):
    return Api().post("/auth/login", json={"email": email, "password": password, **kw})


def test_logout_revokes_the_token(user):
    old = user.token
    assert user.api.post("/auth/logout").status_code in (200, 201)
    assert user.api.get("/auth/me", token=old).status_code == 401


def test_password_change_signs_out_other_sessions(user):
    other_device = login(user.email, user.password).json()["accessToken"]
    new_pw = "N3w!Passw0rd"
    r = user.api.post("/auth/password/change", json={"currentPassword": user.password,
                                                     "newPassword": new_pw, "confirmPassword": new_pw})
    assert r.status_code in (200, 201), r.text
    assert user.api.get("/auth/me", token=other_device).status_code == 401
    assert user.api.get("/auth/me", token=r.json()["accessToken"]).status_code == 200
    assert login(user.email, user.password).status_code == 401
    assert login(user.email, new_pw).status_code == 200


def test_wrong_password_and_unknown_email_look_the_same(user):
    wrong = login(user.email, "Wrong!Pass123")
    unknown = login("nobody-" + user.email, "Wrong!Pass123")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json().get("message") == unknown.json().get("message"), "login reveals which emails exist"


def test_setup_token_is_not_an_access_token():
    mb = Mailbox.create()
    api = Api()
    api.post("/auth/signup", json={"firstName": "Set", "lastName": "Up", "email": mb.address})
    setup = api.post("/auth/email/verify", json={"email": mb.address, "code": mb.wait_for_code()}).json()["setupToken"]
    assert api.get("/auth/me", token=setup).status_code == 401
    assert api.get("/wallets", token=setup).status_code == 401


def test_verification_code_locks_after_five_wrong_attempts():
    mb = Mailbox.create()
    api = Api()
    api.post("/auth/signup", json={"firstName": "Lock", "lastName": "Out", "email": mb.address})
    code = mb.wait_for_code()
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        assert api.post("/auth/email/verify", json={"email": mb.address, "code": wrong}).status_code == 401
    r = api.post("/auth/email/verify", json={"email": mb.address, "code": code})
    assert r.status_code == 401, "correct code still worked after 5 wrong attempts (brute force possible)"


@pytest.mark.parametrize("password", ["Sh0rt!", "alllowercase1!", "ALLUPPERCASE1!", "NoDigitsHere!", "NoSpecial123"])
def test_weak_passwords_are_rejected(password):
    mb = Mailbox.create()
    api = Api()
    api.post("/auth/signup", json={"firstName": "Weak", "lastName": "Pw", "email": mb.address})
    setup = api.post("/auth/email/verify", json={"email": mb.address, "code": mb.wait_for_code()}).json()["setupToken"]
    r = api.post("/auth/password/set", token=setup, json={"password": password, "confirmPassword": password})
    assert r.status_code in (400, 422), f"weak password {password!r} accepted"


def test_duplicate_signup_is_handled_safely(user):
    r = Api().post("/auth/signup", json={"firstName": "Dup", "lastName": "User", "email": user.email})
    assert r.status_code == 409, r.text
    assert login(user.email, user.password).status_code == 200  # original account unaffected


def test_password_reset_requires_the_emailed_code(user):
    api = Api()
    api.post("/auth/password/forgot", json={"email": user.email})
    r = api.post("/auth/password/reset", json={"email": user.email, "newPassword": "Hijack!12345"})
    assert r.status_code == 401
    assert login(user.email, user.password).status_code == 200
