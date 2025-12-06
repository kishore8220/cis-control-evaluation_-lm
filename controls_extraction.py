import re
import json
from PyPDF2 import PdfReader

PDF_PATH = r"C:\Users\ASUS\Desktop\config_llm\CIS_FortiGate_7.4.x_Benchmark_v1.0.0.pdf"
OUTPUT_PATH = "cis_controls_fixed.json"

control_pages = {
    "1.1": (17, 18),
    "1.2": (19, 20),
    "1.3": (21, 22),
}

def extract_pages_text(path, pages_dict):
    reader = PdfReader(path)
    page_texts = {}
    for ctrl_id, (start, end) in pages_dict.items():
        texts = []
        for i in range(start-1, end):
            try:
                texts.append(reader.pages[i].extract_text() or "")
            except:
                texts.append("")
        page_texts[ctrl_id] = "\n".join(texts).replace("\r", "")
    return page_texts

def split_sections(text):
    """Split text into Description, Rationale, Audit, Remediation"""
    sections = {"description": "", "rationale": "", "audit": "", "remediation": ""}
    # regex to match section headers followed by content
    for sec in sections.keys():
        pattern = re.compile(rf"{sec.capitalize()}:\s*(.+?)(?=(\n[A-Z][a-z]+:|\Z))", re.DOTALL | re.IGNORECASE)
        match = pattern.search(text)
        if match:
            sections[sec] = match.group(1).strip()
    return sections

page_texts = extract_pages_text(PDF_PATH, control_pages)
controls = []

for ctrl_id, text in page_texts.items():
    # Find header line (flexible)
    header_match = re.search(rf"({ctrl_id})\s+(Ensure[^\n]+)", text.replace("\n", " "), re.IGNORECASE)
    if header_match:
        title_line = header_match.group(2).strip()
        block = text[header_match.end():].strip()
    else:
        # fallback: first line is title
        lines = text.strip().splitlines()
        title_line = lines[0].strip()
        block = "\n".join(lines[1:])

    # Decide extraction logic
    if "Description:" in title_line or "Rationale:" in title_line:
        # embedded sections in title
        sections = split_sections(title_line)
        title_clean = re.split(r"Description:|Rationale:|Audit:|Remediation:", title_line)[0].strip()
    else:
        # sections in block
        sections = split_sections(block)
        title_clean = title_line

    controls.append({
        "id": ctrl_id,
        "title": title_clean,
        "description": sections["description"],
        "rationale": sections["rationale"],
        "audit": sections["audit"],
        "remediation": sections["remediation"]
    })

with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    json.dump({"controls": controls}, f, indent=2, ensure_ascii=False)

print(f"Extracted {len(controls)} controls → {OUTPUT_PATH}")
