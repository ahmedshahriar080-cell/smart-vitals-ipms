# How to test (Parts 1 and 2)

Do the steps in order. Each one says what you should see. If something differs, copy the message and ask for help.

On Windows type `python`; on Mac or Linux type `python3`. Run every command from this folder (the one that holds `README.md`).

## Step 1 · Install (once)

```
pip install -r requirements.txt
```

You should see: `Successfully installed ...` (or `Requirement already satisfied`).

## Step 2 · Run the automatic tests

```
pytest
```

You should see: `55 passed`.

The first run may print `Saved model not usable ... Training it again: about a minute`. That is normal: a saved model only loads with the same scikit-learn version that made it, so the project trains it again on your computer. It happens once.

## Step 3 · Run the three notebooks

```
jupyter notebook
```

Open each notebook in `notebooks/`, then choose **Run > Run All Cells**.

| Notebook | Takes about | You should see |
|---|---|---|
| `01_first_model.ipynb` | 1 minute | 9 lines starting with `PASS`, no `TODO` or `FIX` |
| `02_model_comparison.ipynb` | 2 minutes | 5 `PASS` lines, a trade-off chart, two confusion matrices |
| `03_alert_policy_and_outage.ipynb` | 3 minutes | 6 `PASS` lines, a bar chart, an outage table |

**Check the numbers.** The written answers quote numbers from the outputs. If your scikit-learn version differs from the one used to write them, a few numbers may change slightly. Where an output and the text disagree, change the text to match your output.

## Step 4 · Run the system without Docker

1. Make your settings file. Windows: `copy .env.example .env`. Mac or Linux: `cp .env.example .env`.
2. Open `.env` and replace the three `change-me...` values with your own text (long and random for the two keys).
3. Create the database with the demo users and patients:

   ```
   python -m app.seed
   ```
   You should see: `Seeded 40 patients`.
4. Open **three terminals** in this folder and run one command in each:

   ```
   python -m app.api
   ```
   ```
   python -m dashboard.app
   ```
   ```
   python -m simulator.run --patients 10 --live
   ```
5. Open http://127.0.0.1:8000 and log in as `dr_khan` with the `DEMO_PASSWORD` from your `.env`.

You should see: a list of patients with coloured status badges; click one to see trend charts, alerts and the limits form. Other logins: `dr_obi` (the other clinician) and `admin`.

Things to try, and what proves a requirement:

| Try this | Proves |
|---|---|
| Log in as `dr_khan`, then as `dr_obi`: each sees different patients | R5 |
| Open a patient and look at the six trend charts | R8 |
| Wait for a red alert, open it, click **Acknowledge** | R4 |
| Set "Critical below" for SpO2 to 96 for one patient and save | R10 |
| Stop the API terminal for a minute, start it again: no readings are lost | R9, R11 |
| Log in as `admin` and open **Admin**: the audit log | R5, R7 |

Stop each terminal with `Ctrl+C`. To start again from nothing, delete `data/smartvitals.db` and repeat from 3.

## Step 5 · Run the system with Docker

Docker Desktop must be running, and `.env` must exist (Step 4, parts 1 and 2).

```
docker compose up --build
```

The first build takes a few minutes (it trains the model inside the image). Then open http://localhost:8000 and log in as in Step 4. Stop with `Ctrl+C`, then `docker compose down`.

This step has not been run by anyone yet. If it fails, run `docker compose logs api` and keep the output.

## Problems

| Message | What to do |
|---|---|
| `No module named ...` | Run Step 1 again |
| `SECRET_KEY and DEVICE_KEY must be set` | You have no `.env` file, or it still has empty values (Step 4) |
| `Address already in use` or `port is already allocated` | Another program uses port 5000 or 8000: close it. On a Mac, port 5000 is often AirPlay Receiver (System Settings > General > AirDrop & Handoff) |
| `wrong username or password` | Use the `DEMO_PASSWORD` that was in `.env` when you ran `python -m app.seed`. If you changed it later, delete `data/smartvitals.db` and seed again |
| `pytest` is not recognised | Use `python -m pytest` |
