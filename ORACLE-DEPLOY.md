# Deploying Emet free forever on an Oracle Cloud VM

A persistent VM on Oracle's **Always Free** tier ($0 forever; a credit card is used only
for identity verification). This is the best home for the web-automation path (Path B),
because the logged-in browser session survives restarts on a real disk.

You get HTTPS with a real certificate and **no domain to buy** (via `sslip.io`).

> The console clicks (Steps 1–3) only you can do. From Step 4 on it's a handful of
> copy-paste commands. Total ~40–60 min, most of it waiting on the VM to provision.

---

## Step 1 — Oracle Cloud account (~10 min)

1. Sign up at **https://www.oracle.com/cloud/free/**. Use a card for verification
   (a temporary ~$1 hold, no charge). Choose an **Always Free**-eligible home region
   **that has Ampere A1 capacity** — your home region is permanent, so pick a large one
   near you (e.g. *US East (Ashburn)*, *UK South (London)*, *Germany Central (Frankfurt)*).
2. Finish signup and land in the OCI Console.

## Step 2 — Provision the ARM VM (~10 min + capacity luck)

1. Console → **☰ menu → Compute → Instances → Create instance**.
2. **Image and shape → Edit shape → Ampere** → **VM.Standard.A1.Flex**. Set **2 OCPUs**
   and **12 GB RAM** (the current Always Free allowance).
3. **Image**: Canonical **Ubuntu 24.04** (or 22.04).
4. **Add SSH keys**: choose **Generate a key pair for me** → **download the private key**
   (`ssh-key-*.key`). You need it to log in — keep it safe.
5. **Boot volume**: default is fine (Always Free covers up to 200 GB total).
6. **Create**. Wait until state = **Running**, then copy the **Public IP address**.

> **"Out of Capacity"?** ARM is in high demand. Retry after a few minutes, or pick a
> different **Availability Domain** in the shape dialog. Persisting for a bit usually works.

## Step 3 — Open the firewall (~5 min) — two layers, both required

**3a. Cloud security list** (Oracle's virtual firewall):
Console → your instance → **Virtual cloud network** link → **Security Lists** → the
default list → **Add Ingress Rules**. Add two rules:

| Source CIDR | IP Protocol | Destination Port |
|---|---|---|
| `0.0.0.0/0` | TCP | `80` |
| `0.0.0.0/0` | TCP | `443` |

**3b. The VM's own iptables** (Oracle's Ubuntu image blocks everything but SSH). You'll
run this over SSH in Step 4 — it's listed here so both layers are in one place.

---

## Step 4 — SSH into the VM

On your Mac (the folder where the key downloaded):
```bash
chmod 600 ~/Downloads/ssh-key-*.key
ssh -i ~/Downloads/ssh-key-*.key ubuntu@<PUBLIC_IP>
```
Then open ports 80/443 in the VM's iptables and persist them:
```bash
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
sudo apt-get update && sudo apt-get install -y netfilter-persistent
sudo netfilter-persistent save
```

## Step 5 — Install Docker (~3 min)

```bash
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker ubuntu
newgrp docker            # or log out/in so the group applies
docker version           # sanity check
```

## Step 6 — Get the code onto the VM

```bash
git clone -b deploy/production-ready https://github.com/namanchitkara2/emet-mvp.git
cd emet-mvp
```
(If the repo is private, use a GitHub token in the URL or add a deploy key.)

## Step 7 — Create the secrets file

```bash
nano .env
```
Paste the filled-in block your assistant gave you (JWT secret, admin login,
`DATABASE_URL`, API keys, and `EMET_CORS_ORIGINS=https://<DASHED_IP>.sslip.io`), then
save (Ctrl-O, Enter, Ctrl-X). Lock it down:
```bash
chmod 600 .env
```

## Step 8 — Launch (first build ~10–15 min on ARM)

`sslip.io` turns your IP into a hostname: `140.238.1.2` → `140-238-1-2.sslip.io`.
```bash
export SITE_ADDRESS=<DASHED_IP>.sslip.io      # e.g. 140-238-1-2.sslip.io
echo "SITE_ADDRESS=$SITE_ADDRESS" >> .env      # so it survives reboots
docker compose -f docker-compose.prod.yml up -d --build
```
Watch it come up:
```bash
docker compose -f docker-compose.prod.yml logs -f emet    # wait for "[emet] ready"
```

## Step 9 — Verify

- `https://<DASHED_IP>.sslip.io/health` → `{"ok": true, ...}` (Caddy fetches a cert on
  first hit — give it ~30 s).
- Open the root URL, log in with the admin email/password from your `.env`.
- **Change the admin password** after first login.

---

## Path B (drive ChatGPT/Claude) — one extra step

The container runs Chromium headless, but the *first* login is interactive and the VM
has no display. So bootstrap the session on your laptop, then copy it up:

1. **Locally**, run Emet headed, open the console, click **connect** for ChatGPT/Claude,
   and sign in (clear any Cloudflare check). This fills `.browser_profile/` on your Mac.
2. Copy that profile into the VM's persistent volume:
   ```bash
   # find the volume mountpoint on the VM
   docker volume inspect emet-mvp_browser-profile --format '{{.Mountpoint}}'
   # from your Mac, scp the local profile up (adjust paths):
   scp -i ~/Downloads/ssh-key-*.key -r .browser_profile/* \
       ubuntu@<PUBLIC_IP>:/tmp/bp/
   # on the VM, move it into the volume and fix ownership (container runs as UID 1000):
   sudo cp -r /tmp/bp/* <MOUNTPOINT>/ && sudo chown -R 1000:1000 <MOUNTPOINT>
   docker compose -f docker-compose.prod.yml restart emet
   ```
The session now persists across restarts. (Reminder from `emet/browser.py`: driving the
consumer web apps is against OpenAI/Anthropic ToS and breaks on their UI changes — Path B
is a demo surface; the gateway (A) and extension-verify (C) paths are the real ones.)

---

## Operating it

```bash
docker compose -f docker-compose.prod.yml ps          # status
docker compose -f docker-compose.prod.yml logs -f     # logs
docker compose -f docker-compose.prod.yml restart     # restart
# update after new code:
git pull && docker compose -f docker-compose.prod.yml up -d --build
```

**Keep-alive:** the VM is always-on (no sleep). **Backups:** all real state is in Neon
(managed). **Cost:** stays $0 as long as you keep the 2 OCPU / 12 GB Always-Free shape.
