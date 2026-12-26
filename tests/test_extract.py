from waferline.ingest.parse import extract_section

def test_longest_section_beats_table_of_contents():
    lines = ["Item 1.", "Item 1A.", "Item 1B.", "Item 1. Business", "real text " * 50, "Item 1A. Risk Factors"]
    section = extract_section(lines, r"item\s+1\.", r"item\s+1a\.")
    assert section.startswith("real text")
