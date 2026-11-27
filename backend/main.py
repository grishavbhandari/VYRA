
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from pdf_processor import extract_text_from_pdf

app = FastAPI(title="VYRA")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"message": "VYRA Backend is running"}


@app.post("/upload-report")
async def upload_report(file: UploadFile = File(...)):

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )

    file_bytes = await file.read()

    if len(file_bytes) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Maximum file size is 10 MB"
        )

    if not file_bytes.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file"
        )

    try:
        extracted_text = extract_text_from_pdf(file_bytes)

        if not extracted_text.strip():
            return {
                "filename": file.filename,
                "message": "No selectable text found. OCR support is needed.",
                "extracted_text": ""
            }

        return {
            "filename": file.filename,
            "message": "PDF processed successfully",
            "extracted_text": extracted_text
        }

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to process PDF"
        )
