# Demonstration guide

## Safety checklist

- Use a disposable Kali Linux VM or isolated test network that you administer.
- Take note of the test client's source IP and verify whether it is listed in `TRUSTED_IPS`.
- Check UFW state and current rule numbers before testing: `sudo ufw status numbered`.
- Ensure you have console access before changing firewall rules.
- Do not expose the demo listener to the public internet.

## Start the server

From the project directory on the Linux lab server:

```bash
sudo ufw status
sudo python3 security_demo.py
```

Expected startup messages:

```text
Security server started on port 8080
Threat threshold: more than 10 requests in 10 seconds
```

The process listens on all interfaces at TCP port 8080. Starting it with `sudo` gives the child UFW command elevated access without an interactive password prompt, and also means the HTTP server runs as root. Keep the host isolated.

## Normal request

From a different machine or container that can reach the lab server:

```bash
curl http://<SERVER_IP>:8080/demo
```

Expected response:

```text
Security server running
```

The server console should report a request count of 1 for that source.

## Threshold demonstration

Only continue if applying a UFW rule to the source address is acceptable in the disposable lab. From the separate client, send 11 requests within 10 seconds:

```bash
for i in $(seq 1 11); do curl -sS http://<SERVER_IP>:8080/demo >/dev/null; done
```

Expected behavior based on the code:

- Counts 1 through 10 are logged without a threat action.
- Count 11 is logged as suspicious.
- For an untrusted source, the server attempts the UFW insert command.
- On a successful command, `[BLOCKED] <CLIENT_IP>` is logged; otherwise, `[ERROR]` and stderr are logged.
- The server continues returning its normal response for the request it is handling.

The expected behavior above is derived from source inspection; it has not been exercised against a real UFW installation as part of preparing the repository.

## n8n demonstration

Import `n8n/workflows/rate-limit-demo.json` using n8n's **Import from File** action. Configure the HTTP Request node's URL for the server's address from the n8n container, then confirm the visible client IP in the server logs. Add that actual address to `TRUSTED_IPS` before executing the example workflow if you intend to use n8n as a trusted generator. See the [README n8n instructions](../README.md#n8n-workflow-integration-and-import).

Do not run the workflow against a server until the network route, source address, and possible firewall block have been reviewed. The workflow export is an example and is not runtime-validated.

## Cleanup

1. Stop the Python server with `Ctrl+C`.
2. Inspect UFW rules with `sudo ufw status numbered`.
3. If the demo inserted a rule, identify its current number and remove only that rule with `sudo ufw delete <rule-number>`.
4. Confirm the rule is gone with `sudo ufw status numbered`.

UFW rule numbers can change after deletion, so re-check the list before removing another rule.
