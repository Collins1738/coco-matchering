# coco-matchering-ui

Clean, dark-themed frontend for the Coco Matchering audio mastering service.

## Usage

### Option 1 — Open directly

Just open `index.html` in your browser:

```bash
open index.html
```

### Option 2 — Serve locally

```bash
python -m http.server 3000
```

Then visit `http://localhost:3000`.

## Configuration

The API base URL is set at the top of `app.js`:

```js
const API_BASE_URL = "http://localhost:8000";
```

Change this if your backend is running on a different host or port.

## How it works

1. Drop or select your **target track** (required)
2. Optionally add a **reference track** (if omitted, the server's default is used)
3. Click **Master My Track**
4. Watch the status steps: Queued → Processing → Done
5. Download your mastered WAV when it's ready

## Requirements

- The `coco-matchering-server` must be running at `http://localhost:8000`
- Redis and the Celery worker must also be running (see server README)
