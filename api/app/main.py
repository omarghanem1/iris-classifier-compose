from contextlib import asynccontextmanager
from datetime import datetime
import logging
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy import DateTime, Float, Integer, String, create_engine, func, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("iris_api")

DATABASE_URL = os.environ["DATABASE_URL"]
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class InferenceRecord(Base):
    __tablename__ = "inference_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sepal_length: Mapped[float] = mapped_column(Float, nullable=False)
    sepal_width: Mapped[float] = mapped_column(Float, nullable=False)
    petal_length: Mapped[float] = mapped_column(Float, nullable=False)
    petal_width: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_species: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sepal_length: float = Field(gt=0, le=10, description="Sepal length in centimetres")
    sepal_width: float = Field(gt=0, le=10, description="Sepal width in centimetres")
    petal_length: float = Field(gt=0, le=10, description="Petal length in centimetres")
    petal_width: float = Field(gt=0, le=10, description="Petal width in centimetres")


class PredictionResponse(BaseModel):
    inference_id: int
    predicted_species: str


def build_classifier():
    iris = load_iris()
    classifier = make_pipeline(
        StandardScaler(), LogisticRegression(max_iter=1000, random_state=42)
    )
    classifier.fit(iris.data, iris.target)
    return classifier, [name.capitalize() for name in iris.target_names]


classifier, species_names = build_classifier()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables are ready; Iris classifier is loaded")
    yield
    engine.dispose()


app = FastAPI(
    title="Iris Classifier API",
    description="Predict an Iris species from four measurements and save each inference to PostgreSQL.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["operations"])
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except SQLAlchemyError as exc:
        logger.exception("Database health check failed")
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc


@app.post("/predict", response_model=PredictionResponse, tags=["prediction"])
def predict(request: PredictionRequest):
    measurements = [
        request.sepal_length,
        request.sepal_width,
        request.petal_length,
        request.petal_width,
    ]
    class_index = int(classifier.predict([measurements])[0])
    predicted_species = species_names[class_index]

    record = InferenceRecord(
        sepal_length=request.sepal_length,
        sepal_width=request.sepal_width,
        petal_length=request.petal_length,
        petal_width=request.petal_width,
        predicted_species=predicted_species,
    )
    try:
        with SessionLocal() as session:
            session.add(record)
            session.commit()
            session.refresh(record)
    except SQLAlchemyError as exc:
        logger.exception("Could not save inference")
        raise HTTPException(status_code=503, detail="Could not save the prediction") from exc

    logger.info("Inference %s predicted %s", record.id, predicted_species)
    return PredictionResponse(
        inference_id=record.id,
        predicted_species=predicted_species,
    )

