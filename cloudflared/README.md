# Cloudflared tunnel credentials

`docker-compose.yml` mounts the tunnel credentials JSON into the
`cloudflared` sidecar service. The credentials file is **not** committed.

Copy yours from the machine where you ran `cloudflared tunnel login`:

```bash
cp ~/.cloudflared/<tunnel-id>.json cloudflared/tunnel.json
chmod 600 cloudflared/tunnel.json
```

The `cloudflared` container runs as `1000:1000`, so the file must be
readable by that uid.
