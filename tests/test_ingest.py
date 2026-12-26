from waferline.ingest.edgar import make_doc_id

def test_doc_id_format():
    assert make_doc_id("tsm", "20-F", 2025) == "tsm-20f-2025"
