from app.services import carts


def test_cart_edits(request_api, buyer, bearer, monkeypatch):
    monkeypatch.setenv("DELIVERY_FEE", "30")

    def call(method, path="", data=None):
        result = request_api(method, "/cart" + path, data, bearer)
        assert result.status_code == 200
        return result.json()

    assert call("GET")["total"] == 0
    first = call("POST", "/items", {"dish_id": "x", "quantity": 2})
    assert first["total"] == 430 and first["version"] == 1
    assert first["eta_minutes"] == 15
    assert call("POST", "/items", {"dish_id": "x"})["items"][0]["quantity"] == 3
    restored = call("PATCH", "/items/x", {"quantity": 2})
    assert restored["total"] == 430 and restored["version"] == 3
    assert call("POST", "/items", {"dish_id": "y"})["eta_minutes"] == 25
    assert call("DELETE", "/items/y")["version"] == 5
    removed = call("PATCH", "/items/x", {"quantity": 0})
    assert removed["version"] == 6 and removed["total"] == 0
    assert call("POST", "/items", {"dish_id": "z"})["restaurant_id"] == "b"
    cleared = call("DELETE")
    assert cleared["version"] == 8 and cleared["items"] == []


def test_cart_errors(db, buyer, bearer, request_api):
    cart = carts.add_item(db, buyer, "x")
    for dish, code in [("q", "RESTAURANT_CLOSED"), ("z", "DIFFERENT_RESTAURANT")]:
        response = request_api("POST", "/cart/items", {"dish_id": dish}, bearer)
        assert response.status_code == 409
        assert response.json()["code"] == code
    assert carts.view_cart(db, buyer) == cart
    other = request_api("POST", "/eval/token", {"city": "Delhi", "diet": "veg"}).json()["token"]
    path = "/carts/" + cart["id"]
    assert request_api("GET", path, token=other).status_code == 404
    assert request_api("GET", path, token=bearer).status_code == 200
