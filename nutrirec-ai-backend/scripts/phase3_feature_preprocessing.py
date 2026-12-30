"""Phase 3 feature contract and unfitted preprocessing factory.

This module is deliberately separate from the active API/model path. It does not
read datasets, split data, fit estimators, train models, or persist artifacts.
Callers must split by evaluation_group_id first and fit the returned pipeline
only inside the training partition/fold.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder

FEATURES = (
    "target_kalori",
    "prioritas",
    "status_alergi",
    *(f"alergen_{i}" for i in range(1, 12)),
    "kalori_kkal",
    "protein_g",
    "karbohidrat_g",
    "lemak_g",
)
CATEGORICAL_FEATURES = ("target_kalori", "prioritas")
BINARY_FEATURES = ("status_alergi", *(f"alergen_{i}" for i in range(1, 12)))
NUMERIC_FEATURES = ("kalori_kkal", "protein_g", "karbohidrat_g", "lemak_g")
TARGET_COLUMN = "y"
LABELS = (1, 2, 3, 4)
ALLOWED_CATEGORIES = {
    "target_kalori": ("Rendah", "Sedang", "Tinggi"),
    "prioritas": (
        "Protein",
        "Karbohidrat",
        "Lemak",
        "Seimbang (tidak ada prioritas khusus)",
    ),
}
FORBIDDEN_FEATURES = frozenset(
    {
        TARGET_COLUMN,
        "rating_original",
        "rating_asli",
        "review_record_id",
        "response_id",
        "submission_uid",
        "evaluation_group_id",
        "source_row",
        "timestamp",
        "food_id",
        "nama_makanan_survei",
        "nama_makanan_dataset",
        "survey_version",
        "catalog_version",
        "preprocessing_version",
    }
)


def build_model_matrix(table: pd.DataFrame) -> pd.DataFrame:
    """Select the ordered, allowlisted model features from a feature table.

    Non-feature lineage/target columns may be present in ``table`` but are
    never copied into X. Missing feature columns are an error; no imputation is
    performed because the reviewed source has no missing feature values.
    """
    if not isinstance(table, pd.DataFrame):
        raise TypeError("Feature input must be a pandas DataFrame")
    missing = [name for name in FEATURES if name not in table.columns]
    if missing:
        raise ValueError(f"Required model features missing: {', '.join(missing)}")
    return table.loc[:, list(FEATURES)].copy()


def validate_model_matrix(matrix: pd.DataFrame) -> pd.DataFrame:
    """Validate a request/inference matrix, rejecting extra or unknown inputs."""
    if not isinstance(matrix, pd.DataFrame):
        raise TypeError("Inference matrix must be a pandas DataFrame")
    if tuple(matrix.columns) != FEATURES:
        raise ValueError("Inference feature columns/order do not match Phase 3 schema")
    if matrix.empty:
        raise ValueError("Inference matrix must contain at least one row")
    if matrix.isna().any().any():
        raise ValueError("Missing feature values are not permitted")

    normalized = matrix.copy()
    for column, allowed in ALLOWED_CATEGORIES.items():
        normalized[column] = normalized[column].astype(str)
        unknown = sorted(set(normalized[column]) - set(allowed))
        if unknown:
            raise ValueError(f"Unknown category in {column}: {unknown}")

    for column in BINARY_FEATURES:
        numeric = pd.to_numeric(normalized[column], errors="coerce")
        values = set(numeric.tolist())
        if not values <= {0, 1, False, True}:
            raise ValueError(f"{column} must contain only binary 0/1 values")
        normalized[column] = numeric.astype("int8")

    for column in NUMERIC_FEATURES:
        values = pd.to_numeric(normalized[column], errors="coerce").to_numpy(dtype=float)
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError(f"{column} must be finite and non-negative")
        normalized[column] = values
    return normalized


def validate_target(values: Sequence[object]) -> np.ndarray:
    """Validate, but never alter, the original ordinal rating target 1–4."""
    target = np.asarray(values)
    if target.ndim != 1 or target.size == 0:
        raise ValueError("Target must be a non-empty one-dimensional sequence")
    try:
        numeric = target.astype(float)
    except (TypeError, ValueError) as exc:
        raise ValueError("Target values must be integer ratings 1–4") from exc
    if not np.isfinite(numeric).all() or not np.equal(numeric, np.floor(numeric)).all():
        raise ValueError("Target values must be integer ratings 1–4")
    if not set(numeric.astype(int)).issubset(LABELS):
        raise ValueError("Target values must be integer ratings 1–4")
    return numeric.astype(int)


class Phase3ModelInputAdapter(BaseEstimator, TransformerMixin):
    """Validate ordered API-shaped inputs and select an allergy sensitivity view."""

    def __init__(self, include_allergy_profile: bool = True):
        self.include_allergy_profile = include_allergy_profile

    def _to_frame(self, X):
        if isinstance(X, pd.DataFrame):
            frame = X.copy()
        else:
            values = np.asarray(X, dtype=object)
            if values.ndim != 2 or values.shape[1] != len(FEATURES):
                raise ValueError(f"Expected a 2D matrix with {len(FEATURES)} Phase 3 features")
            frame = pd.DataFrame(values, columns=FEATURES)
        if tuple(frame.columns) != FEATURES:
            raise ValueError("Candidate model input columns/order differ from Phase 3 schema")
        frame = validate_model_matrix(frame)
        if not self.include_allergy_profile:
            frame = frame.drop(columns=list(BINARY_FEATURES))
        return frame

    def fit(self, X, y=None):
        frame = self._to_frame(X)
        self.n_features_in_ = len(FEATURES)
        self.feature_names_in_ = np.asarray(FEATURES, dtype=object)
        self.output_features_ = tuple(frame.columns)
        return self

    def transform(self, X):
        if not hasattr(self, "output_features_"):
            raise RuntimeError("Phase3ModelInputAdapter must be fitted inside the training pipeline")
        frame = self._to_frame(X)
        if tuple(frame.columns) != self.output_features_:
            raise ValueError("Feature scenario changed after pipeline fitting")
        return frame

    def get_feature_names_out(self, input_features=None):
        if not hasattr(self, "output_features_"):
            raise RuntimeError("Phase3ModelInputAdapter has not been fitted")
        return np.asarray(self.output_features_, dtype=object)


def make_unfitted_preprocessor(include_allergy_profile: bool = True) -> ColumnTransformer:
    """Return an unfitted, deterministic RF preprocessor.

    Categories are schema-declared rather than learned from all rows. Unknown
    categories are rejected by ``validate_model_matrix`` before transform.
    RF inputs are not scaled; the CBF retains its own score calculations.
    """
    encoder = OneHotEncoder(
        categories=[list(ALLOWED_CATEGORIES[name]) for name in CATEGORICAL_FEATURES],
        handle_unknown="error",
        sparse_output=False,
        dtype=np.float64,
    )
    transformers = [("categorical", encoder, list(CATEGORICAL_FEATURES))]
    if include_allergy_profile:
        transformers.append(("binary", "passthrough", list(BINARY_FEATURES)))
    transformers.append(("numeric", "passthrough", list(NUMERIC_FEATURES)))
    return ColumnTransformer(
        transformers=transformers,
        remainder="drop",
        verbose_feature_names_out=False,
    )
