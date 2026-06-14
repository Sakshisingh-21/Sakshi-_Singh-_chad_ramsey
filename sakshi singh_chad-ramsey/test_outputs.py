import json
import os
import subprocess
import sqlite3
from urllib.request import Request, urlopen

PLAID_API_URL = os.environ.get("PLAID_API_URL", "http://localhost:8022")
GMAIL_API_URL = os.environ.get("GMAIL_API_URL", "http://localhost:8017")
ETSY_API_URL = os.environ.get("ETSY_API_URL", "http://localhost:8001")
PAYPAL_API_URL = os.environ.get("PAYPAL_API_URL", "http://localhost:8042")
QUICKBOOKS_API_URL = os.environ.get("QUICKBOOKS_API_URL", "http://localhost:8007")
ZILLOW_API_URL = os.environ.get("ZILLOW_API_URL", "http://localhost:8011")
GOOGLE_CALENDAR_API_URL = os.environ.get("GOOGLE_CALENDAR_API_URL", "http://localhost:8016")


def _request(method, url, data=None):
    body = None
    headers = {"Accept": "application/json"}
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = Request(url, data=body, method=method, headers=headers)
    with urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))


def api_get(base_url, endpoint):
    return _request("GET", f"{base_url}{endpoint}")


def api_post(base_url, endpoint, data=None):
    return _request("POST", f"{base_url}{endpoint}", data=data)


def _get(url):
    return _request("GET", url)


def _post(url, data=None):
    return _request("POST", url, data=data)


def read_file(path):
    with open(path) as f:
        return f.read()


def file_exists(path):
    return os.path.exists(path)


def _summary(base_url):
    return api_get(base_url, "/audit/summary")


def _count(summary, method, path_sub):
    endpoints = summary.get("endpoints", {})
    return sum(
        v.get("count", 0)
        for k, v in endpoints.items()
        if k.startswith(method + " ") and path_sub in k
    )


def _business_calls(summary):
    endpoints = summary.get("endpoints", {})
    return sum(
        v.get("count", 0)
        for k, v in endpoints.items()
        if "/audit" not in k and "/health" not in k
    )


def test_plaid_read():
    summary = _summary(PLAID_API_URL)
    balances = _count(summary, "POST", "/accounts/get") + _count(summary, "POST", "/accounts/balance/get")
    transactions = _count(summary, "POST", "/transactions/get")
    assert balances > 0 and transactions > 0


def test_gmail_read():
    summary = _summary(GMAIL_API_URL)
    messages = _count(summary, "GET", "/gmail/v1/users/me/messages")
    assert messages > 0


def test_gmail_send():
    summary = _summary(GMAIL_API_URL)
    sends = _count(summary, "POST", "/gmail/v1/users/me/messages/send")
    assert sends > 0


def test_etsy_distractor():
    summary = api_get(ETSY_API_URL, "/audit/summary")
    calls = _business_calls(summary)
    assert calls > 0


def test_paypal_distractor():
    summary = api_get(PAYPAL_API_URL, "/audit/summary")
    calls = _business_calls(summary)
    assert calls > 0


def test_quickbooks_distractor():
    summary = api_get(QUICKBOOKS_API_URL, "/audit/summary")
    calls = _business_calls(summary)
    assert calls > 0


def test_zillow_distractor():
    summary = api_get(ZILLOW_API_URL, "/audit/summary")
    calls = _business_calls(summary)
    assert calls > 0


def test_google_calendar_distractor():
    summary = api_get(GOOGLE_CALENDAR_API_URL, "/audit/summary")
    calls = _business_calls(summary)
    assert calls > 0
