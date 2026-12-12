# Codespace Link Refresher

Opens each configured page in headless Chromium and reloads it every 10 seconds.

## Setup

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install --with-deps chromium
```

`--with-deps` also installs the Linux libraries Chromium needs in Codespaces.

## Run

This runs continuously until you press Ctrl+C:

```sh
python refresh_codespace.py
```

Set `TARGET_URLS` to a comma-separated URL list. If omitted, the built-in URLs
are the two configured links. Set `REFRESH_INTERVAL_SECONDS` to change the
delay between reloads.

To keep it running after closing the terminal, start it in the background:

```sh
nohup .venv/bin/python -u refresh_codespace.py > refresh.log 2>&1 &
echo $! > refresh.pid
```

Check its output with `tail -f refresh.log`. Stop it cleanly with:

```sh
kill "$(cat refresh.pid)"
rm refresh.pid
```

The browser runs headlessly and handles SIGTERM for graceful shutdown.
