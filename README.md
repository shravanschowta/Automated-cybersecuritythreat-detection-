# Automated Cybersecurity Threat Detection and Prevention System

A defensive college project that monitors HTTP request rates and, when a client exceeds a configured threshold, attempts to block its source IP with UFW. The included demonstration server is [security_demo.py](security_demo.py); it uses only Python's standard library.

> **Lab use only:** This demo binds to every network interface (`0.0.0.0`) and can add persistent firewall rules. Run it only in an isolated Kali Linux VM or test network with permission. The script is included unchanged from the supplied source and has not been executed as part of preparing this repository.

## Problem statement

Repeated HTTP requests can indicate automated abuse, resource exhaustion, or other suspicious activity. A small lab system can demonstrate a basic response loop: observe requests, identify a rate threshold, and apply a host firewall rule. This project is an educational example, not a production intrusion detection or prevention system.

## Objectives

- Count requests per client IP in a rolling 10-second window.
- Mark traffic as suspicious when it exceeds 10 requests in that window.
- Attempt to insert a UFW deny rule for an untrusted source IP on TCP port 8080.
- Exempt a configured trusted n8n generator from automatic blocking.
- Demonstrate a simple automation path using Docker and an n8n workflow.

## Technologies

| Technology | Use |
| --- | --- |
| Python 3 | HTTP demo server, in-memory request counting, and UFW command invocation |
| Kali Linux | Suggested isolated lab operating system |
| UFW | Host firewall used for the automatic deny rule |
| Docker | Optional isolated deployment for n8n and test clients |
| n8n | Optional workflow automation and traffic-generation integration |

No third-party Python packages are used, so `requirements.txt` is not needed.

## System architecture

```mermaid
flowchart LR
    C[HTTP client / test generator] -->|GET :8080| S[Python SecurityServer]
    S --> W[Rolling 10-second request window per IP]
    W --> D{More than 10 requests?}
    D -->|No| R[HTTP 200 response]
    D -->|Yes, trusted IP| T[Log trusted generator; do not block]
    D -->|Yes, untrusted IP| U[Run UFW deny rule for source IP on TCP 8080]
    U --> F[UFW host firewall]
    T --> R
    U --> R
    N[n8n workflow in Docker] -->|HTTP GET requests| S
    N -. configured trusted source .-> T
```

The n8n workflow is an HTTP client/generator in this example. The Python server performs the detection and invokes UFW; the script does not send alerts or events back to n8n.

## Working methodology

1. The server listens on `0.0.0.0:8080`.
2. For each GET request, it reads the client IP and current time.
3. It removes that IP's timestamps that are 10 seconds old or older, then records the new request.
4. It logs the request count for that IP.
5. On request **11 or later within the rolling 10-second window** (`count > 10`), it:
   - Logs a suspicious-traffic message.
   - Skips the block if the source IP is in `TRUSTED_IPS`.
   - Otherwise runs `sudo ufw insert 1 deny from <IP> to any port 8080 proto tcp`.
6. It logs whether the UFW command succeeded, then returns `Security server running`.

The threshold is strictly **more than 10 requests in 10 seconds**. The counters and duplicate-block tracking are in memory and reset when the server restarts. UFW rules can persist after the process exits.

### UFW behavior and cautions

- The script attempts to block only TCP port 8080, but the inserted UFW rule may remain after the demo ends.
- A successful subprocess exit code means the UFW command returned success; it does not independently verify firewall state or network reachability.
- Run the server with permissions that allow the `sudo ufw` subprocess to execute non-interactively. In a disposable lab, starting the server with `sudo` is one option; doing so runs the HTTP server as root. Do not expose it to untrusted networks.
- Confirm your firewall state and rules before/after testing with `sudo ufw status numbered`. Remove only the test rule you identify, using `sudo ufw delete <rule-number>`.
- The included trusted IP (`172.17.0.2`) is a Docker-network example, not a portable or guaranteed n8n address. Confirm the actual source IP in the server log and adjust `TRUSTED_IPS` for your lab before running n8n traffic.
- The source trusts the client IP reported by the HTTP connection; it does not implement proxy-aware address validation, persistent rate limits, rule expiry, or an allowlist-management interface.

## Installation and execution

### Requirements

- A Linux test machine or isolated Kali Linux VM.
- Python 3.
- UFW installed and configured. Enabling or changing a firewall can affect remote access; use a console or disposable VM.
- Optional: Docker and n8n for the workflow demonstration.

### Start the server

From the project directory on the lab machine:

```bash
python3 --version
sudo ufw status
sudo python3 security_demo.py
```

Starting it with `sudo` is a simple way to let the child `sudo ufw` command run without an interactive password prompt, but it runs the web server with elevated privileges. Use this only in an isolated lab. The server is single-threaded and has no authentication or TLS.

### Send a request

From a separate client on the same isolated test network, replace `<SERVER_IP>` with the lab server's reachable address:

```bash
curl http://<SERVER_IP>:8080/demo
```

The server should log the source IP, path, and current rolling-window count. A single request does not meet the threshold.

## Testing and expected outputs

Do not run the burst test against a production system or a machine whose firewall rules you cannot safely change. Use a disposable VM and a separate client. First confirm that the test client's source IP is not in `TRUSTED_IPS`.

Send 11 GET requests within 10 seconds from the separate client:

```bash
for i in $(seq 1 11); do curl -sS http://<SERVER_IP>:8080/demo >/dev/null; done
```

Expected log shape for the 11th request (illustrative, not a test result):

```text
[REQUEST] <CLIENT_IP> -> /demo | Requests in 10 sec: 11
[THREAT] Suspicious traffic detected from <CLIENT_IP>
[ACTION] Blocking <CLIENT_IP> using UFW
[BLOCKED] <CLIENT_IP>
```

If UFW cannot apply the rule, the script should instead print an `[ERROR]` line containing the command's stderr. A trusted source exceeding the threshold should produce:

```text
[INFO] Trusted n8n generator - not blocking
```

The HTTP response body for requests handled by the server is:

```text
Security server running
```

These are expected outputs based on source inspection. The server, firewall behavior, and sample n8n workflow have **not** been runtime-tested in this environment.

## n8n workflow integration and import

An example workflow export is provided at [n8n/workflows/rate-limit-demo.json](n8n/workflows/rate-limit-demo.json). It is designed to create 11 HTTP GET items on a manual run. This is a traffic generator, not an alerting workflow.

1. Start the server inside your isolated lab.
2. Check the source IP shown in the server logs. If it is the n8n container, configure that actual address in `TRUSTED_IPS` before starting the server. The example's `172.17.0.2` may not match your Docker network.
3. In n8n, open **Workflows** and choose **Import from File** (wording can vary by n8n version).
4. Select `n8n/workflows/rate-limit-demo.json`.
5. Edit the HTTP Request node URL to the address n8n can use to reach the server. For Docker Desktop, `host.docker.internal` may be available; on Linux, configure host-gateway access or use an appropriate shared Docker network and service name.
6. Save the workflow and manually execute it only in the isolated lab. Verify the source IP, 11-request count, and trusted-source log behavior in the server console.

If n8n is not in `TRUSTED_IPS`, its 11th request may trigger an automatic UFW block for the n8n container's source address. Do not execute the sample until you have verified the client address and firewall impact. Workflow compatibility and timing depend on the installed n8n version and network configuration; the included export has not been tested.

## Repository layout

```text
Automated-Cybersecurity-Threat-Detection/
├── .gitignore
├── LICENSE
├── README.md
├── security_demo.py
├── docs/
│   ├── architecture.md
│   └── demonstration.md
└── n8n/
    └── workflows/
        └── rate-limit-demo.json
```
