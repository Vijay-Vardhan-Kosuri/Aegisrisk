def test_add_internal_note_and_filter_applications(client, auth_headers):
    h = auth_headers["creditanalyst"]
    note = client.post(
        "/api/v1/loan-applications/1/notes",
        headers=h,
        json={"note_type": "Underwriting", "content": "Verified salary credits for 6 months."},
    )
    assert note.status_code == 201

    lst = client.get("/api/v1/loan-applications?status=Disbursed&sort_by=requested_amount&sort_dir=desc", headers=h)
    assert lst.status_code == 200
    for item in lst.json()["items"]:
        assert item["status"] == "Disbursed"
# PR 045: Add loan application listing and filtering
