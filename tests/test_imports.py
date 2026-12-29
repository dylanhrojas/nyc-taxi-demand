def test_features_package_importable():
    import src.features

    assert src.features is not None


def test_models_package_importable():
    import src.models

    assert src.models is not None


def test_api_package_importable():
    import src.api

    assert src.api is not None
