# Deploying on TrueNAS SCALE

Learned on TrueNAS SCALE 24.10 (Docker-based apps). Ask the owner before any step that changes the server.

## Layout on the server

One dataset per service, for example `/mnt/<pool>/<app>/`:

```
build/        Dockerfile, the service code, compose.yaml (a copy of the repo files)
data/         models, known faces, debug frames, caches (mounted at /data)
talk/         go2rtc config and its backchannel script (mounted at /config in the relay container)
secrets.env   chmod 600: TOKEN, camera RTSP URLs, API keys, relay password
```

The repo keeps the same files (without `secrets.env`) so the service is versioned with the apps.

## Image

Build the image on the server and point compose at it with `pull_policy: never`. There's no registry to keep in step.

```dockerfile
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends build-essential ffmpeg libgl1 libglib2.0-0 \
 && pip install --no-cache-dir insightface==0.7.3 onnxruntime==1.20.1 opencv-python-headless==4.10.0.84 "numpy<2" \
 && apt-get purge -y build-essential && apt-get autoremove -y && rm -rf /var/lib/apt/lists/*
# Bake the face model in, so the container never downloads at runtime.
RUN python -c "from insightface.app import FaceAnalysis as F; F(name='buffalo_l', root='/models', allowed_modules=['detection','recognition'])"
COPY service.py /app/
EXPOSE 8765
CMD ["python", "-u", "/app/service.py"]
```

- Bake models into the image or keep them in `/data/models`, so a restart never depends on the internet being up.
- `python -u` so `docker logs` shows each line as it happens.
- Pin every version (the set above is one that worked together). An unpinned rebuild months later is a different
  service.

## Compose (custom app)

```yaml
services:
  faces:
    image: faces:1
    pull_policy: never
    restart: unless-stopped
    env_file: /mnt/<pool>/<app>/secrets.env
    volumes:
      - /mnt/<pool>/<app>/data:/data
      - /proc:/host/proc:ro          # per-VM CPU/memory; the TrueNAS API doesn't report it
    mac_address: "02:42:xx:xx:xx:xx"  # reserved in the router for a fixed LAN address
    networks:
      lan: {ipv4_address: <reserved LAN address>}
      other_app: {}                  # a bridge whose gateway reaches the TrueNAS API
    deploy:
      resources:
        limits: {memory: 3G}         # no cpus limit: a quota made the face model ~6x slower
  talk:
    image: alexxit/go2rtc:1.9.10
    restart: unless-stopped
    env_file: /mnt/<pool>/<app>/secrets.env
    volumes:
      - /mnt/<pool>/<app>/talk:/config
    network_mode: "service:faces"    # same LAN address as faces
    depends_on: [faces]
    deploy:
      resources:
        limits: {memory: 512M}
networks:
  lan:   # an existing macvlan; Docker allows one per subnet
    external: true
    name: <existing macvlan network>
  other_app:
    external: true
    name: <existing bridge network>
```

Install once with the TrueNAS UI (Apps → Discover → Custom App, paste the compose) or `midclt call app.create` with
a custom compose config. The app keeps its own copy of that compose (how current TrueNAS SCALE versions behave; confirm
on yours); copying `compose.yaml` into `build/` doesn't
change the running app. Change the compose through the app's Edit screen (or `app.update`) and keep the repo copy in
step.

## Resource numbers that worked

- An always-open RTSP stream on the High channel costs about half a CPU core per camera (two cameras: about 65% of
  one core). Opening on demand was cheaper and missed faces (see `faces.md`).
- Face container: 3 GB memory cap, no CPU cap. Relay: 512 MB.

## Redeploy

`scripts/redeploy.sh` does all of this:

1. Back up the current files on the server: `cp build/service.py build/service.py.bak-YYYYMMDD`.
2. Copy the new files into `build/`.
3. `sudo docker build -t faces:1 .` in `build/`.
4. `sudo midclt call -job app.redeploy <app>` (recreates the containers with the new image and the current
   `secrets.env`).
5. `curl http://<service>:8765/health` until feeds are live.

- The app refuses connections for about 30 s while it redeploys. Clients that post long jobs (the trainer) retry
  6 times, 10 s apart.
- After editing `secrets.env`, redeploy. `docker restart` keeps the old environment.
- Use `midclt call -job app.redeploy`, not `docker compose` by hand: TrueNAS's middleware owns the app's compose
  project.

## Logs

```sh
sudo docker ps --format '{{.Names}}' | grep <app>        # container names look like ix-<app>-faces-1
sudo docker logs -t --since 2h ix-<app>-faces-1 | grep " check "
sudo docker logs -t --since 2h ix-<app>-faces-1 | grep " packages "
```

Log one JSON line per decision, with the numbers behind it. That's what answers "why did it say that".

## Secrets

- One `secrets.env`, `chmod 600`, owned by root. Never `cat` it in a shared terminal or paste it into a chat.
- Shared values (the service token, the relay password) also live in HA's `secrets.yaml` under their own names.
  HA scripts read them from there with a regex, without printing them.
- Read-only keys where the vendor allows it: the TrueNAS API key for health is limited to GET plus
  `reporting.netdata_get_data`. Revoke under Credentials → API Keys.
- Note in the README which secret names exist and what each opens, never the values.

## Backups before change

- Code: `.bak-YYYYMMDD` copy next to the file.
- Face data: `tar czf people-backup-YYYYMMDD.tgz data/faces data/people` before a bulk prune or a format change.
- The service itself moves removed faces to `data/removed/<time>/` instead of deleting, so a slip on the audit page
  can be undone.
- HA VM: take an HA backup before touching the VM's settings; ask before any VM change.
