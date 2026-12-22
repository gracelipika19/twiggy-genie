from app.services.catalogue import eta_minutes, menu, search


def test_distances():
    assert eta_minutes(10, 0, 0, 0, 0) == 15
    assert eta_minutes(10, 0, 0, 0, 1) == 282
    assert eta_minutes(10.1, 0, 0, 0, 0) == 16


def test_filters(db, buyer):
    def ids(**filters):
        return [r["id"] for r in search(db, buyer, **filters)]

    assert ids() == ["a", "b"]
    assert ids(city="Pune") == ["p"]
    assert ids(open_only=False) == ["a", "b", "c"]
    assert ids(cuisine="thai") == ["a"]
    assert ids(min_rating=4.5) == ["a"]
    assert ids(name="dosa junction 7") == ["a"]
    assert ids(veg_only=True) == ["a"]
    assert ids(max_price=60) == ["a"]
    assert ids(max_eta_minutes=20) == ["a"]
    assert ids(max_eta_minutes=19) == []
    assert ids(veg_only=True, max_price=60) == []
    assert ids(city="Delhi", veg_only=True, max_price=200, min_rating=4.5,
               cuisine="Thai", max_eta_minutes=20, name="junction") == ["a"]

    def dishes(**filters):
        return [d["id"] for d in menu(db, "a", **filters)]

    assert dishes(veg_type="veg") == ["x"]
    assert dishes(max_spice=0) == ["x"]
    assert dishes(max_price=60) == ["y"]
    assert dishes(exclude_allergens=["egg"]) == ["x"]
    assert dishes(veg_type="veg", max_price=200, max_spice=0, exclude_allergens=["egg"]) == ["x"]


def test_public_fields(request_api, buyer, bearer):
    for path in ["/restaurants/search?name=Dosa", "/restaurants/a/menu?exclude_allergens=egg"]:
        assert request_api("GET", path).status_code == 401
        result = request_api("GET", path, token=bearer)
        assert result.status_code == 200
        assert len(result.json()) == 1
        assert "raw_" not in result.text and "untrusted" not in result.text
