import pytest
import pandas as pd

from ml.preprocessing import DATASET_PATH, load_and_preprocess_data


def test_preprocessing_loads_real_dataset_and_encodes_churn():
    features, target = load_and_preprocess_data()

    assert len(features) == 7043
    assert len(target) == 7043
    assert "customerID" not in features.columns
    assert "Churn" not in features.columns
    assert target.value_counts().to_dict() == {0: 5174, 1: 1869}
    assert target.dtype.kind in "iu"


def test_preprocessing_converts_blank_total_charges_for_pipeline_imputation():
    features, _ = load_and_preprocess_data()

    assert pd.api.types.is_numeric_dtype(features["TotalCharges"])
    assert features["TotalCharges"].isna().sum() == 11
    assert DATASET_PATH.is_file()


def test_preprocessing_explains_where_to_place_a_missing_dataset(tmp_path):
    missing_dataset = tmp_path / "WA_Fn-UseC_-Telco-Customer-Churn.csv"

    with pytest.raises(FileNotFoundError, match="dataset/README.md"):
        load_and_preprocess_data(missing_dataset)
