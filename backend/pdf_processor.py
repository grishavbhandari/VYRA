
import pymupdf

def extract_text_from_pdf(file_bytes):
    document = pymupdf.open(
    stream=file_bytes,
    filetype="pdf"
)

    extracted_text = ""

    for page_number, page in enumerate(document):
        extracted_text += f"\n--- Page {page_number + 1} ---\n"
        extracted_text += page.get_text()

    document.close()

    return extracted_text
