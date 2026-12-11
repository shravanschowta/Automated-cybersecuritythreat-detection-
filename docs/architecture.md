# Architecture

## Components

- **HTTP client:** Sends GET requests to the demo listener. It may be a separate test client or an n8n workflow.
- **Python server:** `security_demo.py` accepts requests on TCP port 8080, reads the connection's client address, and keeps request timestamps in memory.
- **Rate detector:** For each client IP, expired timestamps (10 seconds old or older) are removed. A new request is suspicious when the resulting count is greater than 10.
- **Trusted-source check:** Addresses listed in `TRUSTED_IPS` are logged but are not automatically blocked.
- **UFW response:** For an untrusted source that exceeds the threshold, the server runs `sudo ufw insert 1 deny from <IP> to any port 8080 proto tcp`.
- **n8n / Docker:** Optional traffic automation. n8n sends requests to the server; Docker networking determines the address and route visible to the server.

## Request flow

```mermaid
sequenceDiagram
    participant Client as HTTP client / n8n
    participant Server as Python server
    participant Counter as Per-IP rolling window
    participant Firewall as UFW
    Client->>Server: GET /path
    Server->>Counter: Expire old timestamps; append now
    Counter-->>Server: Count in last 10 seconds
    alt Count <= 10
        Server-->>Client: HTTP 200
    else Count > 10 and source trusted
        Server-->>Client: HTTP 200; log trusted source
    else Count > 10 and source untrusted
        Server->>Firewall: Insert deny rule for source on TCP/8080
        Firewall-->>Server: Command result
        Server-->>Client: HTTP 200
    end
```

The HTTP response remains the same regardless of whether a client was flagged or whether UFW returned an error. The console log is the demo's observable status output.

## Boundaries and limitations

- Detection state is process-local and is not shared across instances or persisted.
- The server is single-threaded, unauthenticated, unencrypted, and bound to all interfaces.
- The firewall rule is not automatically removed or expired.
- `TRUSTED_IPS` is a source-code constant; the example Docker IP may not match the deployed n8n container.
- This is a demonstration of a rate threshold and firewall command, not a complete security product.
