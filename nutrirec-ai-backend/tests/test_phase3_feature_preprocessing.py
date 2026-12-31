import pandas as pd
import pytest
from sklearn.compose import ColumnTransformer

from scripts.phase3_feature_preprocessing import (
    ALLOWED_CATEGORIES,
    FEATURES,
    build_model_matrix,
    make_unfitted_preprocessor,
    validate_model_matrix,
    validate_target,
)


def valid_frame(rows=2):
    data = {
        "target_kalori": ["Rendah", "Sedang"],
        "prioritas": ["Protein", "Seimbang (tidak ada prioritas khusus)"],
        "status_alergi": [0, 1],
        **{f"alergen_{i}": [0, int(i == 1)] for i in range(1, 12)},
        "kalori_kkal": [250.0, 320.0],
        "protein_g": [12.0, 18.0],
        "karbohidrat_g": [30.0, 25.0],
        "lemak_g": [8.0, 14.0],
    }
    return pd.DataFrame({name: values[:rows] for name, values in data.items()}, columns=FEATURES)


def test_feature_order_is_stable_and_metadata_is_not_selected():
    source = valid_frame()
    source["y"] = [3, 4]
    source["rating_original"] = [3, 4]
    source["evaluation_group_id"] = ["opaque-a", "opaque-b"]
    source["food_id"] = [1, 2]
    matrix = build_model_matrix(source)
    assert tuple(matrix.columns) == FEATURES
    assert not {"y", "rating_original", "evaluation_group_id", "food_id"}.intersection(matrix.columns)


def test_missing_features_are_rejected():
    with pytest.raises(ValueError, match="Required model features missing"):
        build_model_matrix(valid_frame().drop(columns=["lemak_g"]))


def test_unknown_category_is_rejected_before_transform():
    matrix = valid_frame()
    matrix.loc[0, "prioritas"] = "Prioritas baru"
    with pytest.raises(ValueError, match="Unknown category"):
        validate_model_matrix(matrix)


def test_validation_requires_canonical_order_no_extra_columns_and_binary_values():
    matrix = valid_frame()
    normalized = validate_model_matrix(matrix)
    assert tuple(normalized.columns) == FEATURES
    assert str(normalized["status_alergi"].dtype) == "int8"
    assert str(normalized["protein_g"].dtype) == "float64"
    with pytest.raises(ValueError, match="columns/order"):
        validate_model_matrix(matrix[ list(reversed(FEATURES)) ])
    with pytest.raises(ValueError, match="columns/order"):
        validate_model_matrix(matrix.assign(y=[3, 4]))
    matrix.loc[0, "status_alergi"] = 2
    with pytest.raises(ValueError, match="binary"):
        validate_model_matrix(matrix)


def test_missing_or_nonfinite_nutrition_is_rejected():
    matrix = valid_frame()
    matrix.loc[0, "protein_g"] = float("nan")
    with pytest.raises(ValueError, match="Missing feature"):
        validate_model_matrix(matrix)
    matrix = valid_frame()
    matrix.loc[0, "protein_g"] = float("inf")
    with pytest.raises(ValueError, match="finite and non-negative"):
        validate_model_matrix(matrix)


def test_target_preserves_only_integer_ratings_one_to_four():
    assert validate_target([1, 2, 3, 4]).tolist() == [1, 2, 3, 4]
    with pytest.raises(ValueError, match="ratings 1–4"):
        validate_target([0, 1])
    with pytest.raises(ValueError, match="integer ratings"):
        validate_target([2.5])


def test_preprocessor_is_unfitted_and_schema_declares_fixed_categories():
    preprocessor = make_unfitted_preprocessor()
    assert isinstance(preprocessor, ColumnTransformer)
    assert not hasattr(preprocessor, "transformers_")
    assert tuple(ALLOWED_CATEGORIES["target_kalori"]) == ("Rendah", "Sedang", "Tinggi")
    assert ALLOWED_CATEGORIES["prioritas"][-1] == "Seimbang (tidak ada prioritas khusus)"


def test_one_hot_encoding_shape_and_feature_names_are_stable_on_unit_fixture():
    # Tiny in-memory unit fixture only; no project survey rows are fitted here.
    matrix = validate_model_matrix(valid_frame())
    preprocessor = make_unfitted_preprocessor()
    encoded = preprocessor.fit_transform(matrix)
    names = preprocessor.get_feature_names_out().tolist()
    assert encoded.shape == (2, 23)  # 3 + 4 one-hot columns, 12 binary, 4 numeric
    assert len(names) == len(set(names)) == 23
    assert names[:3] == [
        "target_kalori_Rendah",
        "target_kalori_Sedang",
        "target_kalori_Tinggi",
    ]


def test_preprocessor_can_exclude_allergy_profile_for_sensitivity_model():
    matrix = validate_model_matrix(valid_frame())
    preprocessor = make_unfitted_preprocessor(include_allergy_profile=False)
    encoded = preprocessor.fit_transform(matrix.drop(columns=["status_alergi", *[f"alergen_{i}" for i in range(1, 12)]]))
    assert encoded.shape == (2, 11)  # 7 one-hot + 4 numeric; allergy profile excluded
    assert all("alergen_" not in name and name != "status_alergi" for name in preprocessor.get_feature_names_out())
