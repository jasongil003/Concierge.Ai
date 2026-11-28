# Private, synthetic-data staging

Use a dedicated Linux VM. A candidate for no-cost compute is an Oracle Cloud
Always Free VM, subject to capacity and account eligibility; verify the VM,
disk and network allocation are Always Free before provisioning. Do not
upgrade the account to a paid plan for this setup. On an Arm host, confirm the
pinned images, Python wheels, and PostgreSQL client install build natively before
calling the environment usable.

This profile uses key-authenticated SSH as the outer access control. It does
not require a domain or a paid VPN. There is no public listener for the app,
TLS proxy, database, or metrics.

1. At both the cloud firewall and the VM firewall, allow SSH only from named
   testers' current source IPs. Disable SSH passwords and root login.
   Keep all public inbound HTTP, HTTPS, and application ports closed. Testers
   should use individual SSH accounts or keys. For a forwarding-only account,
   restrict local forwarding to `127.0.0.1:8443` and give it no shell or other
   forwarding targets. Verify host keys out of band.
2. Start the repository's single-worker Docker Compose profile in a dedicated
   checkout/project. Confirm the Compose proxy is published only on
   `127.0.0.1:8080`. Generate separate, random staging-only bootstrap,
   encryption, backup and metrics secrets; store them in a private environment
   file on the host. Do not import a hotel backup, use live guest data, or attach
   real ANTlabs, PMS, WLAN, notification or AI provider accounts. Stage with a
   new synthetic property and only the built-in facts/actions that do not
   require an external provider. If copying `.env.example`, replace
   `ANTLABS_MODE=mock` with `ANTLABS_MODE=browser_handoff` to satisfy strict
   production configuration, and leave the gateway connection unconfigured.
3. Configure the staged app with:
   ```dotenv
   CANONICAL_HOSTS=concierge-staging.test
   PUBLIC_BASE_URL=https://concierge-staging.test:8443
   ADMIN_ALLOWED_CIDRS=127.0.0.1/32
   FORWARDED_ALLOW_IPS=172.29.0.2,172.29.0.1
   ```
   Those are the default Nginx container and host bridge addresses, not broad
   networks. Check actual addresses if the Docker network differs. A dedicated
   VM without untrusted shell users or containers is assumed. Keep the existing
   app admin login and property-scoped access rules in place.
4. Run Caddy on the VM using [the staging Caddyfile](../deploy/staging/Caddyfile).
   Confirm it listens only on `127.0.0.1:8443`. Transfer only the Caddy root
   **certificate**, never its private key, over a verified administrative
   channel. Verify its fingerprint and trust it only on a dedicated test
   device/profile. Remove that trust after testing. Map
   `concierge-staging.test` to `127.0.0.1` on the tester's machine. Open a tunnel:
   ```sh
   ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8443:127.0.0.1:8443 TESTER@VM
   ```
   The test URL is `https://concierge-staging.test:8443`. Do not use a public
   preview URL or disable certificate verification.

Before sharing access, verify that (a) the VM's public address cannot serve
the app on 80, 443, 8080 or 8443, (b) access fails with the tunnel off or
without an authorized SSH key, (c) an authorized tester gets valid HTTPS
through the tunnel, and (d) the guest and admin views and APIs work, admin
still requires authentication, and synthetic records persist through a
restart. Treat an unexpected result as a blocker, not a reason to remove
network or origin guards. This staging profile is not a substitute for
testing the hotel's actual guest VLAN, captive portal, PMS, and recovery.
