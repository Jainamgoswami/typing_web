def _escape_pdf_text(s: str) -> str:
    return (s or "").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)").replace("\r", " ").replace("\n", " ")


def build_simple_result_pdf(result: dict) -> bytes:
    """Build a minimal one-page PDF for a typing result."""
    lines = [
        "TYPEFLOW - Typing Test Result",
        "----------------------------------------",
        f"Date: {result.get('date', '')}",
        f"Mode: {result.get('mode', '')}",
        f"Difficulty: {result.get('difficulty', '')}",
        f"Language: {result.get('language', '')}",
        f"Duration: {result.get('duration', '')}",
        "",
        f"Net WPM: {result.get('wpm', '')}",
        f"Gross WPM: {result.get('gross_wpm', '')}",
        f"CPM: {result.get('cpm', '')}",
        f"Accuracy: {result.get('accuracy', '')}%",
        f"Consistency: {result.get('consistency', '')}%",
        "",
        f"Correct Characters: {result.get('correct_chars', '')}",
        f"Incorrect Characters: {result.get('incorrect_chars', '')}",
        f"Total Characters: {result.get('total_chars', '')}",
        f"Correct Words: {result.get('correct_words', '')}",
        f"Incorrect Words: {result.get('incorrect_words', '')}",
        f"Errors per Minute: {result.get('errors_per_min', '')}",
        f"Completion Rate: {result.get('completion_rate', '')}%",
        "",
        f"Performance: {result.get('label', '')}",
        "Type Faster. Think Smarter. Master Every Keystroke.",
    ]

    # Build content stream
    y = 760
    content_parts = ["BT", "/F1 16 Tf", f"50 {y} Td ({_escape_pdf_text(lines[0])}) Tj"]
    y -= 28
    content_parts.append("/F1 10 Tf")
    for line in lines[1:]:
        y -= 18
        if y < 50:
            break
        content_parts.append(f"1 0 0 1 50 {y} Tm ({_escape_pdf_text(line)}) Tj")
    content_parts.append("ET")
    stream = "\n".join(content_parts)
    stream_bytes = stream.encode("latin-1", errors="replace")

    objects = []
    def add_obj(body: str):
        objects.append(body)
        return len(objects)

    # 1 font, 2 content, 3 page, 4 pages, 5 catalog
    font_obj = add_obj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    content_obj = add_obj(f"<< /Length {len(stream_bytes)} >>\nstream\n{stream}\nendstream")
    page_obj = add_obj(f"<< /Type /Page /Parent 4 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 {font_obj} 0 R >> >> /Contents {content_obj} 0 R >>")
    pages_obj = add_obj(f"<< /Type /Pages /Kids [{page_obj} 0 R] /Count 1 >>")
    catalog_obj = add_obj(f"<< /Type /Catalog /Pages {pages_obj} 0 R >>")

    # Assemble PDF
    out = bytearray()
    out.extend(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    xref = []
    for i, body in enumerate(objects, start=1):
        xref.append(len(out))
        out.extend(f"{i} 0 obj\n".encode("latin-1"))
        out.extend(body.encode("latin-1", errors="replace"))
        out.extend(b"\nendobj\n")
    xref_start = len(out)
    out.extend(f"xref\n0 {len(objects)+1}\n".encode("latin-1"))
    out.extend(b"0000000000 65535 f \n")
    for pos in xref:
        out.extend(f"{pos:010d} 00000 n \n".encode("latin-1"))
    out.extend(f"trailer\n<< /Size {len(objects)+1} /Root {catalog_obj} 0 R >>\nstartxref\n{xref_start}\n%%EOF\n".encode("latin-1"))
    return bytes(out)
