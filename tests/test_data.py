import pandas as pd

from stockwise_core import data as D


def test_sample_loads_and_cleans():
    raw = D.load_sample()
    rep = D.quality_report(raw)
    assert rep.rows > 0 and raw["category"].nunique() > 100       # sampel asli: banyak kategori ternama
    assert not raw["category"].str.startswith("Category ").any()   # category_id terpetakan ke nama
    assert rep.invalid_price > 0                                   # dataset asli memuat price 0
    cleaned, log = D.clean(raw)
    assert cleaned["asin"].is_unique
    assert (cleaned["price"] > 0).all()
    assert log["akhir"] == len(cleaned)


def test_weights_and_profit():
    cleaned, _ = D.clean(D.load_sample())
    for m in D.WEIGHT_METHODS:
        df = D.apply_weights(cleaned, m)
        assert (df["display_weight"] >= 1).all()
        assert df["display_weight"].dtype.kind == "i"
    df = D.add_profit(D.apply_weights(cleaned), 20)
    assert (df["est_profit"] - df["price"] * 0.2).abs().max() < 0.01


def test_alias_columns_and_weight_column():
    raw = pd.DataFrame({"product_name": ["a", "b"], "actual_price": ["$1,200.50", "₹99"],
                        "category": ["X", "Y"], "display_weight": [3, None]})
    df = D.apply_weights(D.normalize(raw))
    assert df["price"].tolist() == [1200.50, 99.0]
    assert df.loc[0, "display_weight"] == 3 and df.loc[0, "weight_source"] == "dataset"
    assert df.loc[1, "weight_source"] == "estimasi"


def test_sample_rows_deterministic():
    raw = D.read_csv(D.SAMPLE_PRODUCTS)
    a, b = D.sample_rows(raw, 100), D.sample_rows(raw, 100)
    assert len(a) == 100 and a["asin"].tolist() == b["asin"].tolist()
    assert len(D.sample_rows(raw, 0)) == len(raw)


def test_list_price_zero_means_missing():
    raw = pd.DataFrame({"asin": ["a"], "price": [10.0], "listPrice": [0.0]})
    assert D.normalize(raw)["list_price"].isna().all()
