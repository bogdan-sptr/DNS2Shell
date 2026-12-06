from mitm_project.ssl.rewriter import (
    clean_response_headers,
    remove_secure,
    rewrite_body,
)


def test_body_links_are_rewritten():
    body = b'<a href="https://web.lab/login">login</a>'
    assert rewrite_body(body, "text/html") == b'<a href="http://web.lab/login">login</a>'


def test_images_are_not_touched():
    data = b"\x89PNG https://web.lab/"
    assert rewrite_body(data, "image/png") == data


def test_hsts_is_removed_and_location_rewritten():
    headers = clean_response_headers([
        ("Strict-Transport-Security", "max-age=31536000"),
        ("Location", "https://web.lab/"),
    ])
    assert ("Location", "http://web.lab/") in headers
    assert all(name.lower() != "strict-transport-security" for name, _ in headers)


def test_secure_flag_is_removed_from_cookie():
    assert remove_secure("sid=abc; Path=/; Secure; HttpOnly") == "sid=abc; Path=/; HttpOnly"