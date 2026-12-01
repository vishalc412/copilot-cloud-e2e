# Python with requests: calling {{PRODUCER}} with your client certificate.
# verify= on every call. Never only session.verify: REQUESTS_CA_BUNDLE or CURL_CA_BUNDLE in the
# environment replace a session's verify (trust_env is on by default) and the producer's CA is lost.
import requests

response = requests.get(
    "{{ENDPOINT}}",
    cert=("/etc/tls/{{PRODUCER}}/client.crt", "/etc/tls/{{PRODUCER}}/client.key"),  # client.crt: leaf, then intermediate
    verify="/etc/tls/{{PRODUCER}}/ca-bundle.pem",  # a path, never False
    timeout=10,
    allow_redirects=False,
)
response.raise_for_status()
print(response.status_code)
