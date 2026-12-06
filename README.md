# Resilient Bus Tracking and Time of Arrival Prediction

The driver's phone browser sends GPS every 5 seconds. A regression model predicts arrival
times. If the signal is lost, the server estimates the bus position along the route, labels it
**ESTIMATED** and lowers the confidence until live data returns. No special hardware.

## 1. Folder structure

```
resilient-bus-tracking/
├── README.md, render.yaml, .gitignore, start_backend.bat / start_backend.sh
├── tools/make_media.py                     draws the videos and app icons
├── backend/
│   ├── .env, .env.example, requirements.txt, simulate_bus.py
│   ├── app/            main, config, database, models, schemas, auth, geo, validation,
│   │   │               preprocessing, features, predictor, resilient, tracking,
│   │   │               services, seed
│   │   └── routers/    gps.py, bus.py, routes.py, compare.py, admin.py
│   ├── ml/             dataset, generate_training_data, train_models, evaluate
│   ├── data/sample_route.json
│   ├── models_store/
│   └── tests/test_core.py
└── frontend/
    ├── package.json, vite.config.js, index.html, vercel.json, .env, .env.example
    ├── public/         _redirects, manifest.webmanifest, sw.js, icons/, images/, videos/
    └── src/            main.jsx, App.jsx, api.js, i18n.jsx, icons.jsx, styles.css
        ├── pages/      Home, Passenger, Driver, Models, Admin, Help
        ├── components/ MapView, MapPicker, Search, StatusPanel, StopsList, BarChart,
        │               RouteEditor, BusManager, Video, BusAnimation, busSvg
        ├── hooks/      usePolling, useWakeLock, usePersistent, useSeconds
        └── lib/        queue, format, notify
```

## 2. Requirements
Python 3.10 or newer, Node.js 20 or newer, and internet access (packages and map tiles).

## 3. Run locally (three terminals)

### Terminal 1: backend
Easiest: double-click `start_backend.bat` (Windows) or run `./start_backend.sh` (Mac/Linux).

Manual way:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python ml/generate_training_data.py  # SYNTHETIC data
python ml/train_models.py            # trains 3 models, saves the best
python ml/evaluate.py                # data-gap comparison for the Insights page
python -m unittest discover -s tests -v
uvicorn app.main:app --reload
```
Wait for `Uvicorn running on http://127.0.0.1:8000`. API test page: http://127.0.0.1:8000/docs

### Terminal 2: frontend
```bash
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173**

### Terminal 3: simulator
```bash
cd backend
source .venv/bin/activate            # Windows: .venv\Scripts\activate
python simulate_bus.py
```
It starts a trip on bus 1 and loses the signal after about 60 seconds. Watch the Track page
change from green LIVE to orange ESTIMATED and back.

| Option | Meaning |
|---|---|
| `--dropout-chance 0.1` | lose the signal more often |
| `--first-dropout 20` | first loss after 20 s |
| `--no-dropout` | perfect network |
| `--queue` | upload the missed readings after reconnecting |
| `--bus 2`, `--speed 45`, `--pin 1234`, `--server URL` | other settings |

## 4. Pages and features
| Address | What it has |
|---|---|
| `/` | home page with videos, how it works, features |
| `/track` | search, live map, confidence gauge, stop timeline with countdowns, favourites, arrival alert, share link |
| `/driver` | start/stop, GPS signal bars, trip timer, distance, offline queue. Demo PIN `1234` |
| `/models` | MAE, RMSE, R² charts and resilient against frozen tracker |
| `/admin` | add, edit, delete routes (by map click) and buses; trip history. Token = `ADMIN_TOKEN` |
| `/help` | problem, solution, architecture, driver instructions |

Also: light and dark mode, English and Kannada (main passenger and driver text; the Admin,
Insights and Help pages and some detail messages are in English), and install to home screen.

**Pictures.** The maroon and beige background is original artwork in
`frontend/public/images/hero-bg.jpg`. Replace it with your own photo (same name) if you like.

**Videos.** `frontend/public/videos` holds two original animations drawn by
`tools/make_media.py`. To use your own recording, replace `hero.mp4` or `how-it-works.mp4`
(and the matching `.jpg` poster) with files you have the right to use.

**Alerts** work only while the Track page is open. **Install to home screen** needs the built,
HTTPS version (for example the Vercel deployment).

**Admin limits.** A route or bus with a running trip cannot be edited or deleted. Changing a
route's stops or shape deletes its learned travel times, and deleting a bus deletes its data.
Check the Kannada wording with a fluent reader.

**Updating from the earlier version:** unzip into a new folder and run the start script.

## 5. Test on a real phone
Browsers give GPS only on **HTTPS** or localhost, so `http://192.168.x.x:5173` will not work.

**ngrok** (free account):
1. Install ngrok and run `ngrok config add-authtoken <your token>`.
2. With backend and frontend running: `ngrok http 5173`
3. Open the `https://...` address on the phone and add `/driver`. Tap **Visit** on the warning page.

One tunnel is enough because Vite forwards `/api` to the backend. Keep `VITE_API_URL` empty.
The free plan has a monthly request limit (20,000 when this was written) and polling every 5 s
uses 720 per hour for each open page. Close tabs you do not need. Alternative:
`cloudflared tunnel --url http://localhost:5173`.

**Driver instructions:** keep the page open and in front, with the screen on, and keep the phone
charging. Mobile browsers pause background pages. The page asks for a Screen Wake Lock; if it
shows "refused" or "unsupported", increase the screen timeout and switch off battery saver.
Readings are saved on the phone when offline and uploaded later. After reloading the page,
enter the PIN and start the same route again to upload what is left.

## 6. Deploy for free
Push the project to a GitHub repository first.

### Backend on Render
1. New > **Blueprint** > select the repository (uses `render.yaml`).
2. Type your own `ADMIN_TOKEN` and `SEED_DRIVER_PIN`.
3. After the build, open `https://<your-service>.onrender.com/` and check `"status":"ok"`.

Free tier limits: the service sleeps after 15 idle minutes and takes about a minute to wake.
Files are not kept: new readings, trips and admin-added routes are **lost** on restart, redeploy
or sleep. The demo route and model are rebuilt at build time. That is fine for a demo; for real
use, move to a hosted database.

### Backend on Railway (alternative)
Create a project from the repository, set the root directory to `backend`, use the same build
and start commands and variables as in `render.yaml`. Railway gives a one-time trial credit and
then a limited free plan, so check current terms.

### Frontend on Vercel or Netlify
| Setting | Value |
|---|---|
| Root / base directory | `frontend` |
| Build command | `npm run build` |
| Output / publish directory | Vercel: `dist`. Netlify: `dist` inside the base directory |
| Environment variable | `VITE_API_URL=https://<your-service>.onrender.com` |

Then set `CORS_ORIGINS` on the backend to the frontend address and redeploy.
To test a deployed backend with the simulator:
`python simulate_bus.py --server https://<your-service>.onrender.com --pin <your PIN>`

## 7. How it works

**Data preparation:** remove impossible coordinates/speeds and poor accuracy, remove duplicates,
drop late readings, sort by time, snap to the route, scale features (inside the sklearn
pipeline), split 80:20 by whole trips. Historical averages come from training trips only.

**Model:** features are distance to next stop, current speed, hour, weekday and historical
average travel time. Target: seconds to arrival. ETA to a later stop = time to the next stop +
prediction for each following segment. The best model is chosen by cross-validation on training
trips, so the test trips stay unseen.

**Resilient mode** (after `DATA_LOST_AFTER_SECONDS` = 15):
```
v_hat    = alpha * v_last + (1 - alpha) * v_hist      alpha = 0.6
s_hat(t) = s_last + v_hat * dt
c(dt)    = exp(-dt / tau)                             tau = 120 s
```
After `OFFLINE_AFTER_SECONDS` = 600 the bus is shown as offline. Change values in
`backend/.env` and restart.

## 8. Results (SYNTHETIC data)
These numbers come from invented trips. They show that the method works in the simulation,
**not** how accurate it is on real roads. Small differences on your computer are normal.

Time to next stop, 60 unseen trips:

| Model | MAE (s) | RMSE (s) | R² |
|---|---|---|---|
| Linear Regression | 30.69 | 40.65 | 0.731 |
| Random Forest (chosen) | 23.07 | 34.44 | 0.807 |
| Gradient Boosting | 22.90 | 33.27 | 0.820 |

Random Forest and Gradient Boosting are nearly equal. Random Forest had the slightly lower
cross-validation error (21.73 against 21.81 s), so it was chosen; Gradient Boosting scored
slightly better on the test trips.

Data gaps (`python ml/evaluate.py`):

| Gap | Position MAE, resilient | Position MAE, frozen | ETA MAE, resilient | ETA MAE, frozen |
|---|---|---|---|---|
| 30 s | 54 m | 179 m | 26.7 s | 37.2 s |
| 60 s | 120 m | 366 m | 33.4 s | 59.2 s |
| 90 s | 161 m | 554 m | 39.5 s | 80.7 s |
| 120 s | 208 m | 734 m | 46.4 s | 109.6 s |
| 180 s | 299 m | 1081 m | 60.8 s | 163.0 s |

At 180 s the resilient ETA has negative R² (-0.20): it beats the frozen tracker but is no longer
a dependable prediction, which is why confidence drops.

## 9. API
| Method and path | Auth |
|---|---|
| `POST /api/trips/start`, `/api/trips/stop` | `X-Driver-Pin` |
| `POST /api/gps` | `X-Driver-Pin` |
| `GET /api/buses`, `/api/bus/{id}/status` | none |
| `GET /api/routes`, `/api/routes/{id}/stops` | none |
| `POST /api/admin/routes`, `PUT` and `DELETE /api/admin/routes/{id}` | `X-Admin-Token` |
| `POST /api/admin/buses`, `PUT` and `DELETE /api/admin/buses/{id}` | `X-Admin-Token` |
| `GET /api/admin/trips`, `/api/admin/check` | `X-Admin-Token` |
| `GET /api/models/compare` | none |

## 10. Troubleshooting
| Problem | Fix |
|---|---|
| "Site can't be reached" | the server is not running; keep its terminal open and use `localhost` on the same computer |
| `python` not recognized | install Python and tick "Add to PATH", or use `py` |
| `No module named 'app'` | run commands from the `backend` folder |
| Page loads but "Cannot reach the server" | start the backend on port 8000 |
| GPS error on phone | use the HTTPS address and allow location |
| PIN changed in `.env` but old one still works | delete `backend/bus.db`, then run the data script again |
| Models page empty | run both ML scripts and restart the backend |

## 11. Limitations
- Demo stop coordinates are approximate and joined by straight lines. For a road-shaped route,
  paste a detailed path on the Admin page.
- Training data is synthetic. Collect real trips and retrain before claiming real accuracy.
- Recorded GPS is not yet converted into new training data automatically.
- A PIN is basic security: there is no limit on repeated guesses. Use long PINs.
- Estimation assumes the bus stays on its route.
