import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = Path(
    os.getenv(
        "MODEL_PATH",
        str(BASE_DIR / "models" / "silakom_equipment_recommender_augmented_v1.joblib"),
    )
)

model_bundle: dict[str, Any] | None = None


class RecommendationRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    lab: str = Field(min_length=1, max_length=150)
    class_name: str = Field(alias="className", min_length=1, max_length=100)
    subject: str = Field(min_length=1, max_length=200)
    student_count: int = Field(alias="studentCount", ge=1, le=1000)
    purpose: str = Field(min_length=1, max_length=2000)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global model_bundle
    if not MODEL_PATH.is_file():
        raise RuntimeError(
            f"File model tidak ditemukan: {MODEL_PATH}. "
            "Letakkan file .joblib di folder backend/models/ atau atur MODEL_PATH."
        )

    loaded = joblib.load(MODEL_PATH)
    if not isinstance(loaded, dict) or "pipeline" not in loaded or "mlb" not in loaded:
        raise RuntimeError(
            "Format model tidak sesuai. Backend mengharapkan dictionary berisi 'pipeline' dan 'mlb'."
        )

    model_bundle = loaded
    print(f"Model SILAKOM berhasil dimuat: {MODEL_PATH.name}")
    yield
    model_bundle = None


app = FastAPI(
    title="SILAKOM AI Equipment Recommendation API",
    version="1.1.0",
    description="API rekomendasi perangkat laboratorium menggunakan model machine learning SILAKOM.",
    lifespan=lifespan,
)

# Untuk lokal: ALLOWED_ORIGINS=*
# Untuk deployment: isi dengan origin aplikasi/web yang benar-benar digunakan.
allowed_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "*").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.get("/")
def root():
    return {"service": "SILAKOM AI Equipment Recommendation API", "docs": "/docs"}


@app.get("/health")
def health():
    return {
        "status": "ok" if model_bundle is not None else "not_ready",
        "model_loaded": model_bundle is not None,
        "model_file": MODEL_PATH.name,
    }


@app.post("/recommend-equipment")
def recommend_equipment(payload: RecommendationRequest):
    if model_bundle is None:
        raise HTTPException(status_code=503, detail="Model AI belum tersedia.")

    input_df = pd.DataFrame(
        [
            {
                "purpose": payload.purpose.strip(),
                "lab_name": payload.lab.strip(),
                "class_name": payload.class_name.strip(),
                "subject": payload.subject.strip(),
                "student_count": payload.student_count,
            }
        ]
    )

    try:
        prediction = model_bundle["pipeline"].predict(input_df)[0]
        mlb = model_bundle["mlb"]
        equipment_names = [
            str(mlb.classes_[index])
            for index, value in enumerate(prediction)
            if int(value) == 1
        ]
    except Exception as exc:
        # Detail teknis dicatat di server; respons tidak membocorkan traceback ke klien.
        print(f"Prediction error: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=500,
            detail="Terjadi kesalahan saat menghasilkan rekomendasi perangkat.",
        ) from exc

    return {
        "success": True,
        "model": "SILAKOM Equipment Recommender - Augmented v1",
        "recommendations": [
            {"equipment": name, "source": "ML_PREDICTION"}
            for name in equipment_names
        ],
        "notice": (
            "Rekomendasi dihasilkan oleh model yang dilatih menggunakan dataset sintetis. "
            "Periksa kesesuaian perangkat dan kondisi inventaris bersama laboran."
        ),
    }
