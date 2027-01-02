def test_user_can_list_and_mark_notification_read(client, auth_headers):
    h = auth_headers["fraudinvestigator"]
    lst = client.get("/api/v1/notifications", headers=h).json()
    assert len(lst) >= 1
    nid = lst[0]["id"]
    mark = client.post(f"/api/v1/notifications/{nid}/read", headers=h)
    assert mark.status_code == 200
    assert mark.json()["is_read"] is True
