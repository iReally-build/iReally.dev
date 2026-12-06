# Deploying iReally.dev

One DigitalOcean Droplet runs everything with Docker Compose:

```
internet ──> Caddy (ports 80/443, HTTPS, static files)
                ├─ /api/*            ──> API (FastAPI) ──> Postgres
                └─ pages (/watch/3)  ──> API fills the title and preview tags into index.html
```

- `deploy/docker-compose.prod.yml` — the three containers.
- `deploy/Caddyfile` — HTTPS, the `www` redirect, and what goes to the API.
- `deploy/.env.prod` — secrets. Exists only on the Droplet, never in git.
- `deploy/deploy.sh` — ship a new version. `deploy/backup.sh` — dump the database.

Try the whole stack on your own machine first with `make prod-local`
(https://localhost, with a certificate your browser will warn about), and stop it with
`make prod-local-down`.

Throughout this page, `<ip>` is the Droplet's IP address, and commands starting with `dc` use
this shortcut, run from `~/ireally` on the Droplet:

```sh
alias dc='docker compose -f deploy/docker-compose.prod.yml --env-file deploy/.env.prod'
```

## Part 1 — One-time setup

### 1. Create the Droplet
- [ ] DigitalOcean → Create → Droplet: **Ubuntu 24.04 LTS**, Basic, 1 vCPU / 2 GB RAM
      (1 GB is too tight for building the images).
- [ ] Authentication: **SSH key** (not a password). Add your public key (`~/.ssh/id_ed25519.pub`).
- [ ] Note the IP address and check you can log in: `ssh root@<ip>`.

### 2. Point the domain at it (Namecheap)
- [ ] Namecheap → Domain List → `ireally.dev` → Advanced DNS. Add two **A Records**:

      | Type | Host | Value | TTL |
      |---|---|---|---|
      | A Record | `@` | `<ip>` | Automatic |
      | A Record | `www` | `<ip>` | Automatic |

- [ ] Remove any other `A`, `CNAME` or "URL Redirect" record for `@` or `www` (Namecheap adds
      parking records by default).
- [ ] Wait until both names answer with the Droplet IP:

      ```sh
      dig +short ireally.dev A
      dig +short www.ireally.dev A
      ```

  Do this **before** the first deploy. Caddy asks Let's Encrypt for certificates the moment it
  starts; if DNS is not ready the requests fail, and repeated failures are rate-limited.

### 3. Prepare the server (as root)
`ssh root@<ip>`, then:

- [ ] Update, and install Docker from Docker's official script:

      ```sh
      apt-get update && apt-get -y upgrade
      curl -fsSL https://get.docker.com | sh
      ```

- [ ] Create a non-root user for the app, allowed to use Docker, with your SSH key:

      ```sh
      adduser --disabled-password --gecos "" deploy
      usermod -aG docker deploy
      install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
      install -m 600 -o deploy -g deploy /root/.ssh/authorized_keys /home/deploy/.ssh/authorized_keys
      ```

  Membership of the `docker` group is as powerful as root on this machine, so this user is
  about not working as root day to day, not about containing an attacker.

- [ ] Turn on the firewall, allowing only SSH and the web ports. Allow SSH **first**, or you
      lock yourself out:

      ```sh
      ufw allow OpenSSH
      ufw allow 80/tcp
      ufw allow 443/tcp
      ufw allow 443/udp
      ufw --force enable
      ufw status
      ```

  Note: ports that Docker publishes skip `ufw`. That is fine here because only Caddy publishes
  ports (80 and 443); Postgres and the API publish none.

- [ ] Check the new user works, from your own machine: `ssh deploy@<ip> docker ps`.

### 4. Get the code and the secrets (as deploy)
`ssh deploy@<ip>`, then:

- [ ] Clone the repository (it is public, so no key is needed):

      ```sh
      git clone https://github.com/iReally-build/iReally.dev.git ~/ireally
      cd ~/ireally
      ```

- [ ] Create `deploy/.env.prod` with fresh secrets. This writes the password into both places
      that need it:

      ```sh
      PW=$(openssl rand -hex 24)
      sed -e "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$PW/" \
          -e "s/ireally:change-me@/ireally:$PW@/" \
          -e "s/^VIEW_HASH_SALT=.*/VIEW_HASH_SALT=$(openssl rand -hex 32)/" \
          deploy/.env.prod.example > deploy/.env.prod
      chmod 600 deploy/.env.prod
      grep -c change-me deploy/.env.prod   # must print 0
      ```

  The database keeps the password it was first started with. To change it later you must
  change it inside Postgres too (`ALTER USER`), not only in this file.

- [ ] Create the production GitHub OAuth App: GitHub → Settings → Developer settings →
      OAuth Apps → New OAuth App.

      | Field | Value |
      |---|---|
      | Homepage URL | `https://ireally.dev` |
      | Authorization callback URL | `https://ireally.dev/api/v1/auth/github/callback` |

  Then "Generate a new client secret", and put both values and a token-signing secret into
  `deploy/.env.prod`:

      ```sh
      nano deploy/.env.prod     # set GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET
      sed -i "s/^JWT_SECRET=.*/JWT_SECRET=$(openssl rand -hex 32)/" deploy/.env.prod
      grep -c change-me deploy/.env.prod   # must print 0
      ```

  Local development uses a second OAuth App with the callback
  `http://localhost:8000/api/v1/auth/github/callback`; its values go in the repo-root `.env`.
  Changing `JWT_SECRET` later signs everyone out.

### 5. First deploy
- [ ] From **your own machine**, in the repo: `deploy/deploy.sh deploy@<ip>`.
      The first run builds the images and takes a few minutes. It ends with
      `Deployed and healthy`.
- [ ] Open https://ireally.dev — an empty feed, with a valid certificate (padlock).
- [ ] Check that `http://ireally.dev` and `https://www.ireally.dev` both end up there.

### 6. Add the first channel and videos
The admin CLI runs inside the API container. On the Droplet, in `~/ireally`:

```sh
dc exec api python -m app.cli create-channel --username <you> --slug <channel> --name "<Channel name>"
dc exec api python -m app.cli create-project --channel <channel> --slug <project> --name "<Project name>" \
    --description "..." --url https://... --repo-url https://...
dc exec api python -m app.cli add-video --channel <channel> --project <project> --episode 1 \
    --url "https://youtu.be/<id>"
```

Videos must be Public or Unlisted on YouTube.

Use your exact **GitHub username** for `--username`. The first time that GitHub account signs
in on the site, it takes over this user and therefore owns the channel.

### 7. Make yourself an admin
Admins approve new channels and can remove content, at `https://ireally.dev/admin`. The only
way to become one is this command on the Droplet, in `~/ireally`:

- [ ] Sign in on the site once with GitHub (this creates your user), then:

      ```sh
      dc exec api python -m app.cli set-admin --username <your-github-username>
      ```

- [ ] Reload the site: an "Admin" link appears in the header.

Add `--revoke` to take admin rights away again. Channels that creators make in the Studio wait
under **Pending** there until you approve them; channels made with the CLI are approved at once.

### 8. Nightly backups
- [ ] On the Droplet as `deploy`, run one by hand: `~/ireally/deploy/backup.sh`.
- [ ] Schedule it: `crontab -e`, and add

      ```
      15 3 * * * $HOME/ireally/deploy/backup.sh >> $HOME/backups/backup.log 2>&1
      ```

Dumps go to `~/backups` and are deleted after 14 days. They live on the same Droplet, so they
protect against mistakes, not against losing the Droplet. Copy one to your own machine now and
then: `scp deploy@<ip>:backups/<file> .`

## How pages get their title and link preview

The website is one `index.html` plus JavaScript, and crawlers that build link previews
(LinkedIn, Slack) do not run JavaScript. So Caddy serves real files itself (`/assets/*`,
images) and sends every other address to the API, which returns `index.html` with that page's
`<title>`, description and Open Graph tags filled in. `/sitemap.xml` and `/robots.txt` come
from the API too.

- The API gets `index.html` from Caddy over an internal port (`http://caddy:8080`, not
  published to the internet), set as `INDEX_HTML_URL` in `docker-compose.prod.yml`. It fetches
  it on every page request and keeps no copy, so after a deploy it can never hand out an old
  `index.html` that points at JavaScript files which no longer exist.
- If the API is down or answers with an error, Caddy serves the plain `index.html` itself. The
  site still loads; only the page-specific tags are missing until the API is back.
- Check a page the way a crawler sees it: `curl -s https://ireally.dev/watch/1 | grep og:`.
  For a real preview, paste a link into LinkedIn's Post Inspector
  (https://www.linkedin.com/post-inspector/). LinkedIn remembers previews for about a week;
  the inspector refreshes them.

## Sign-in from the phone app

Nothing new to configure. The app signs in through the same GitHub OAuth App and callback as
the website; afterwards the API sends the phone's browser back to the app at an address
starting with `ireally://`, the app's own scheme, which is the only one allowed by default.

Two cases would need a change:

- **The app's scheme changes** (`scheme` in `mobile/app.json`): set
  `MOBILE_REDIRECT_PREFIXES=<new-scheme>://` in `deploy/.env.prod` and deploy.
- **Trying Expo Go against the live site**: Expo Go uses `exp://` addresses, which production
  refuses. You can allow them for a test with `MOBILE_REDIRECT_PREFIXES=ireally://,exp://`,
  but remove it again straight afterwards: while it is set, a crafted sign-in link could
  deliver someone's sign-in to another person's Expo project.

## Part 2 — Day to day

### Deploy an update
```sh
git push origin main
deploy/deploy.sh deploy@<ip>
```

The script pulls `main` on the server, builds the images, restarts the containers, and checks
`https://ireally.dev/api/v1/health`. Database migrations run automatically each time the API
container starts; if one fails, the API does not start and the script reports the failure.
The site is briefly unavailable (a few seconds) while containers restart.

### Read logs
```sh
dc ps                          # what is running, and is it healthy
dc logs --tail 100 api         # API (and migration) output
dc logs --tail 100 caddy       # HTTPS and certificate messages
dc logs -f                     # follow everything live
```

### Back up and restore
```sh
~/ireally/deploy/backup.sh                                   # writes ~/backups/ireally-<date>.sql.gz
gunzip -c ~/backups/<file> | dc exec -T db psql -U ireally -d ireally
```

Restoring **replaces** the current contents of every table with the dump's. Take a fresh
backup first if the current data might matter.

### Roll back
The safe way is to undo the change in git and deploy again, on your own machine:

```sh
git revert <bad-commit>
git push origin main
deploy/deploy.sh deploy@<ip>
```

If the site is down and you need the previous version immediately, on the Droplet:

```sh
cd ~/ireally
git log --oneline -5              # find the last good commit
git reset --hard <good-commit>
dc up -d --build --wait
```

The next `deploy.sh` moves the server forward to `main` again, so still fix or revert the bad
commit. Rolling back code does **not** undo database migrations. If the bad commit included a
migration, either restore a backup taken before it, or run
`dc run --rm api alembic downgrade <previous-revision>` **before** resetting the code.

### If something looks wrong
- Certificate errors right after the first deploy: check DNS (step 2), then `dc logs caddy`.
- `deploy.sh` fails at the health check: `dc ps` and `dc logs --tail 100 api`.
- Out of disk: `docker system df`, then `docker image prune -a` removes unused images.
