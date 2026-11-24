# One image for the three services (api, dashboard, simulator). Each service starts it with a different command.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/app/src:/app MPLBACKEND=Agg
WORKDIR /app
COPY requirements-app.txt .
RUN pip install --no-cache-dir -r requirements-app.txt
COPY src ./src
COPY app ./app
COPY dashboard ./dashboard
COPY simulator ./simulator
COPY data/sim_patients.csv data/sim_vitals.csv ./data/
# Train the model inside the image, so it always matches the scikit-learn version installed above (about a minute).
RUN python -m svitals.training
RUN useradd --create-home appuser && mkdir /data && chown appuser /data
USER appuser
