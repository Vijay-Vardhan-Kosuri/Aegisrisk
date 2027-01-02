def test_document_upload_validates_extension_and_stores_metadata(client, auth_headers):
    h = auth_headers["loanofficer"]
    ok = client.post(
        "/api/v1/loan-applications/1/documents",
        headers=h,
        data={"document_type": "Income Proof"},
        files={"file": ("salary_slip.pdf", b"%PDF-1.4 sample content", "application/pdf")},
    )
    assert ok.status_code == 201
    assert ok.json()["file_name"] == "salary_slip.pdf"

    bad = client.post(
        "/api/v1/loan-applications/1/documents",
        headers=h,
        data={"document_type": "Executable"},
        files={"file": ("malware.exe", b"MZ", "application/octet-stream")},
    )
    assert bad.status_code == 400
# PR 039: Add customer document management
