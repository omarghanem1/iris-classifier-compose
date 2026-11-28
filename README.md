# Iris Classifier: FastAPI, Streamlit, and PostgreSQL

A small containerized Iris classifier. The Streamlit form sends the four flower measurements to a FastAPI `POST /predict` endpoint. The API predicts Setosa, Versicolor, or Virginica and writes each prediction and its measurements to PostgreSQL.

## Requirements

- Docker Desktop with Docker Compose

## Start the full stack

From the project root, run:

```sh
docker compose up --build
```

Open the Streamlit UI at <http://localhost:8501> and the interactive FastAPI docs at <http://localhost:8000/docs>. Use the four centimeter measurements in the form and press **Predict species**. The result includes an inference ID for the row saved in PostgreSQL.

The UI reaches the API at `http://api:8000` inside Compose. `api` is the Compose service name; `localhost` would point back to the UI container.

## Verify inference logging

After making one or more predictions, run:

```sh
docker compose exec db psql -U iris -d iris_db -c "SELECT id, sepal_length, sepal_width, petal_length, petal_width, predicted_species, created_at FROM inference_records ORDER BY id DESC LIMIT 10;"
```

The PostgreSQL service uses the official lightweight `postgres:16-alpine` image and a named `postgres_data` volume. The volume keeps the records when the containers stop or are recreated.

## Stop the stack

```sh
docker compose down
```

To also erase the saved database records and volume, run `docker compose down -v`.

## Configuration

`api/.env` contains the Compose database URL. Its database name, username, and password match the `db` service in `compose.yaml`. These credentials are for this local assignment only.

## Services

- **db** — PostgreSQL 16 Alpine with a persistent volume and readiness health check.
- **api** — FastAPI, scikit-learn Iris classifier, SQLAlchemy inference logging, and Swagger docs.
- **ui** — Streamlit form that calls the API over the Compose network.

