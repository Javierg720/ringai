# Security Rotation Checklist

This repo previously contained hardcoded credentials in source files, docs, and config.
All source-level references have been migrated to environment variables on branch
`security/rotate-secrets`. **The old values remain in git history** and must be
treated as compromised. Rotate every secret below before merging anything to `main`.

---

## 1. Revoke + regenerate on provider dashboards

Open each dashboard, revoke the listed key, issue a new one, then paste the new
value into `sonus_ai/.env` (copy from `sonus_ai/.env.template` first).

### 1.1 Groq  (env: `GROQ_API_KEY`)
- Dashboard: https://console.groq.com/keys
- Revoke: the key starting `gsk_8GEx...` (and the second one starting `gsk_HEH4...` leaked in `SESSION_NOTES_2025-12-12.md`).
- Create new key -> paste into `sonus_ai/.env` as `GROQ_API_KEY=`

### 1.2 Deepgram  (env: `DEEPGRAM_API_KEY`)
- Dashboard: https://console.deepgram.com/project/_/settings/api-keys
- Revoke: `ba94c7f4...` and `8e11a728...`
- Create new key -> `DEEPGRAM_API_KEY=`

### 1.3 xAI / Grok  (env: `XAI_API_KEY`)
- Dashboard: https://console.x.ai/team/default/api-keys
- Revoke: `xai-UmoA...` and `xai-rLOX...`
- Create new key -> `XAI_API_KEY=`

### 1.4 Google Gemini  (env: `GEMINI_API_KEY`)
- Dashboard: https://aistudio.google.com/app/apikey
- Revoke: `AIzaSy...4Ak`
- Create new key -> `GEMINI_API_KEY=`

### 1.5 Google OAuth (web client)  (env: `GOOGLE_OAUTH_CLIENT_SECRET`)
- Dashboard: https://console.cloud.google.com/apis/credentials (project `nice-theory-480419-c8`)
- Find OAuth 2.0 Client ID `371650...d8.apps.googleusercontent.com`
- **Reset client secret** (delete the current one `GOCSPX-GTMw...`)
- Copy new client_id + client_secret into `sonus_ai/.env`:
  - `GOOGLE_OAUTH_CLIENT_ID=`
  - `GOOGLE_OAUTH_CLIENT_SECRET=`
- Render runtime file:  `envsubst < sonus_ai/google_credentials.json.template > sonus_ai/google_credentials.json`

### 1.6 AWS (IAM user `connectcredentials`)  (env: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`)
- Dashboard: https://console.aws.amazon.com/iam/home#/users/details/connectcredentials?section=security_credentials
- **Deactivate then delete** the leaked access key (starts `AKIAUA...` — see git history on `main` for the full value)
- Create new access key -> save to `sonus_ai/.env`
- Also rotate IAM console password for `connectcredentials` user (old: `524420...` - see git history for full value). Set `AWS_CONSOLE_PASSWORD=` in password manager, not in `.env` if you're not using it programmatically.

### 1.7 SignalWire  (env: `SIGNALWIRE_TOKEN`)
- Dashboard: https://jmglobal.signalwire.com/ -> API -> Personal Access Tokens
- Revoke the leaked token (starts `PT660840...` - see git history on `main` for full value)
- Create new PAT -> `SIGNALWIRE_TOKEN=`
- SignalWire trunk SIP endpoint password (old: `Secure...` - see git history for full value) must also be rotated in the SignalWire space under SIP endpoints -> `SIGNALWIRE_SIP_PASSWORD=`

### 1.8 VoIP Studio SIP trunk  (env: `VOIPSTUDIO_SIP_PASSWORD`)
- Dashboard: https://voipstudio.com/ -> Account -> SIP Credentials (user `410158`)
- Reset password (old: `3r3!...` - see git history for full value) -> `VOIPSTUDIO_SIP_PASSWORD=`

### 1.9 Asterisk internal endpoints (no external dashboard — edit on server)
These are set in `/etc/asterisk/pjsip.conf` and `/etc/asterisk/manager.conf`.
Generate strong random passwords, write them to `sonus_ai/.env`, then **render** the
configs via envsubst during deploy:
- `ASTERISK_AMI_PASSWORD=`   (replaces `admin123` in `manager.conf [admin]`)
- `TESTPHONE_SIP_PASSWORD=`  (replaces `test123`)
- `SUPERVISOR_SIP_PASSWORD=` (replaces `monitor123`)
- `WEBPHONE_SIP_PASSWORD=`   (replaces `webphone123`)

Render command on the dialer host:
```bash
cd /path/to/ringai/sonus_ai/asterisk/conf
set -a; source /path/to/ringai/sonus_ai/.env; set +a
envsubst < pjsip.conf    > /etc/asterisk/pjsip.conf
envsubst < manager.conf  > /etc/asterisk/manager.conf
asterisk -rx "core reload"
```

### 1.10 Host OS credentials
- Sudo password on dialer VPS (old: `0000`). Change with `passwd` on the host. Prefer: configure `NOPASSWD` sudoers for the asterisk CLI and leave `SUDO_PASSWORD` unset.
- IONOS VPS root at `74.208.155.38` (old: `Jednx...` - see git history for full value). SSH in, run `passwd`, and ideally disable password auth (`PasswordAuthentication no` in `/etc/ssh/sshd_config`). Set `VPS_ROOT_PASSWORD=` only if needed for automation.
- Webspace SFTP (`a2316665@access-5019121259.webspace-host.com`) -> reset in IONOS/webspace control panel. `SFTP_PASSWORD=`

### 1.11 Private keys on disk
These were committed to the repo and are compromised:
- `sonus_ai/keypair.pem`  -> AWS EC2 keypair. Delete the keypair in EC2 console, create a new one, rotate on any instance using it.
- `sonus_ai/asterisk/conf/asterisk.key` + `asterisk.pem` -> regenerate with `openssl req -new -x509 ...` and redeploy.
- `sonus_ai/cert.pem` -> reissue via your CA / certbot.

---

## 2. Deploy the new values

```bash
# On the dialer host
cd /path/to/ringai
git fetch origin
git checkout security/rotate-secrets
cp sonus_ai/.env.template sonus_ai/.env
$EDITOR sonus_ai/.env   # paste every new value from step 1

# Render asterisk configs
cd sonus_ai/asterisk/conf
set -a; source ../../.env; set +a
envsubst < pjsip.conf   > /etc/asterisk/pjsip.conf
envsubst < manager.conf > /etc/asterisk/manager.conf
sudo asterisk -rx "core reload"

# Render google_credentials.json
cd /path/to/ringai/sonus_ai
envsubst < google_credentials.json.template > google_credentials.json

# Restart services
sudo systemctl restart sonus-ai  # or however the FastAPI app is supervised
```

---

## 3. How to verify zero remaining hardcoded secrets

Run these from the repo root. Each command must print **no output**.

```bash
# API keys
rg -n 'gsk_[A-Za-z0-9]{30,}'      --glob '!.git'
rg -n 'xai-[A-Za-z0-9]{30,}'      --glob '!.git'
rg -n 'AKIA[0-9A-Z]{16}'          --glob '!.git' --glob '!*.md'
rg -n 'AIza[0-9A-Za-z_-]{30,}'    --glob '!.git'
rg -n 'GOCSPX-[A-Za-z0-9_-]+'     --glob '!.git'
rg -n 'Vfy0SOi[A-Za-z0-9/+=]{20,}' --glob '!.git'  # old AWS secret prefix
rg -n 'ba94c7f4[a-f0-9]{20,}'      --glob '!.git'  # old Deepgram key prefix

# Plaintext passwords
rg -n '"0000"'                    --glob '!.git'
rg -n 'webphone123|admin123|monitor123|test123' --glob '!.git' --glob '!SECURITY_ROTATION.md'
# Also check the leaked human-readable passwords from docs:
rg -nF 'SecurePass'   --glob '!.git' --glob '!SECURITY_ROTATION.md'
rg -nF '3r3!'         --glob '!.git' --glob '!SECURITY_ROTATION.md'
rg -nF '524420jG'     --glob '!.git' --glob '!SECURITY_ROTATION.md'
rg -nF 'JednxpA7'     --glob '!.git' --glob '!SECURITY_ROTATION.md'

# Private keys in source (should only match .template / .example files)
rg -n 'BEGIN (RSA |EC )?PRIVATE KEY' --glob '!.git' --glob '!*.template'
```

If any command returns output, **do not merge**. Patch the remaining location and re-run.

---

## 4. CRITICAL: git history still contains the old secrets

This rotation branch only cleans the *current* tree. Anyone with repo access (or
any archived clone / fork / GitHub backup) can still read the original secrets by
checking out an older commit. Options, in order of preference:

1. **Best**: after all keys above are revoked on their dashboards, the history
   is defanged — the old strings are worthless. Consider this the primary
   defense. Rotation > history rewrite.

2. **Additionally**: rewrite history to purge the raw values. Requires all
   collaborators to re-clone.

   Build a replacements file from an older commit (where the secrets are still
   intact) without copy-pasting the full values into this doc:

   ```bash
   # Using git filter-repo (preferred over BFG)
   pip install git-filter-repo
   cd ringai
   git checkout main   # the pre-rotation tree still has the secrets
   # Extract each secret into a local file (NOT committed)
   {
     grep -ohE 'gsk_[A-Za-z0-9]{30,}'     -r sonus_ai | sort -u
     grep -ohE 'xai-[A-Za-z0-9]{30,}'     -r sonus_ai | sort -u
     grep -ohE 'AKIA[0-9A-Z]{16}'         -r sonus_ai | sort -u
     grep -ohE 'AIza[0-9A-Za-z_-]{30,}'   -r sonus_ai | sort -u
     grep -ohE 'GOCSPX-[A-Za-z0-9_-]+'    -r sonus_ai | sort -u
     grep -ohE 'ba94c7f4[a-f0-9]{32}' -r sonus_ai | sort -u
     grep -ohE '[A-Za-z0-9/+=]{40}' -r sonus_ai/AMAZON_CONNECT_STATUS.md | sort -u  # AWS secret
     grep -ohE 'PT[a-f0-9]{48}'           -r sonus_ai | sort -u
     # Hard-coded plaintext passwords. Copy these from the original `main` branch
     # tree before filter-repo runs (or `git show main:FILE | grep ...`).
     printf '%s\n' 'webphone123' 'admin123' 'monitor123' 'test123' '"0000"'
   } | awk 'NF {print $0 "==>REMOVED"}' > /tmp/replacements.txt
   git checkout security/rotate-secrets
   git filter-repo --replace-text /tmp/replacements.txt
   rm /tmp/replacements.txt
   git push --force --all
   git push --force --tags
   ```

   Coordinate with every collaborator — they will need fresh clones.

3. **Nuclear option**: create a new repo (`apex-dialer`) by copying the cleaned
   working tree (no git history) and archiving `ringai`. This is already on the
   roadmap per the task brief.

---

## 5. Files still containing sensitive-looking data (not code-patched)

The following are *documentation / memory* files where the secrets were mentioned
as text. They have been redacted to `${VAR_NAME}` placeholders, but the files
themselves are not runtime code. Review and decide whether to keep them:

- `claude.md`
- `SAVEDMEMORY.txt`
- `sonus_ai/SESSION_NOTES_2025-12-12.md`
- `sonus_ai/AMAZON_CONNECT_STATUS.md`
- `sonus_ai/AWS_ACCESS_KEYS_NEEDED.md`
- `sonus_ai/.opencode/memory.md`

Consider deleting these from the future `apex-dialer` repo entirely.
