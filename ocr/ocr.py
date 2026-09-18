import os
import re
import tempfile
from datetime import datetime
from typing import Optional

import cv2
import easyocr

from fastapi import FastAPI, UploadFile, File, Form, HTTPException


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="SIH OCR & Information Extraction Module",
    description="OCR and structured information extraction from identity documents"
)


# ============================================================
# EASYOCR MODEL
# ============================================================

print("Loading EasyOCR model...")

reader = easyocr.Reader(
    ["en"],
    gpu=False
)

print("EasyOCR model loaded successfully.")


# ============================================================
# OCR
# ============================================================

def perform_ocr(image_path: str):

    image = cv2.imread(image_path)

    if image is None:
        raise ValueError(
            "Unable to read the document image."
        )

    # --------------------------------------------------------
    # Resize image
    # --------------------------------------------------------

    original_height, original_width = image.shape[:2]

    scale = 2

    resized = cv2.resize(
        image,
        (
            original_width * scale,
            original_height * scale
        ),
        interpolation=cv2.INTER_CUBIC
    )

    # --------------------------------------------------------
    # Convert to grayscale
    # --------------------------------------------------------

    gray = cv2.cvtColor(
        resized,
        cv2.COLOR_BGR2GRAY
    )

    # --------------------------------------------------------
    # Improve contrast
    # --------------------------------------------------------

    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    enhanced = clahe.apply(gray)

    # --------------------------------------------------------
    # Reduce small amount of noise
    # --------------------------------------------------------

    enhanced = cv2.GaussianBlur(
        enhanced,
        (3, 3),
        0
    )

    # --------------------------------------------------------
    # Adaptive threshold
    # --------------------------------------------------------

    threshold = cv2.adaptiveThreshold(
        enhanced,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11
    )

    # --------------------------------------------------------
    # OCR versions
    # --------------------------------------------------------

    images_to_try = [
        resized,
        enhanced,
        threshold
    ]

    all_results = []

    # --------------------------------------------------------
    # Run EasyOCR
    # --------------------------------------------------------

    for img in images_to_try:

        try:

            results = reader.readtext(
                img,
                detail=1,
                paragraph=False,
                mag_ratio=1.5,
                text_threshold=0.5,
                low_text=0.3,
                link_threshold=0.3
            )

            if results:
                all_results.append(results)

        except Exception as e:

            print(
                "OCR pass failed:",
                str(e)
            )

    # --------------------------------------------------------
    # No OCR result
    # --------------------------------------------------------

    if not all_results:
        return []

    # --------------------------------------------------------
    # Select best OCR result
    # --------------------------------------------------------

    best_result = None
    best_score = -1

    for results in all_results:

        if not results:
            continue

        confidence_values = []

        text_length = 0

        for bounding_box, text, confidence in results:

            if text and text.strip():

                confidence_values.append(
                    float(confidence)
                )

                text_length += len(
                    text.strip()
                )

        if not confidence_values:
            continue

        average_confidence = (
            sum(confidence_values)
            / len(confidence_values)
        )

        # Score based on confidence + amount of text
        text_score = min(
            text_length / 200,
            1.0
        )

        score = (
            average_confidence * 0.7
            + text_score * 0.3
        )

        if score > best_score:

            best_score = score
            best_result = results

    # --------------------------------------------------------
    # No useful result
    # --------------------------------------------------------

    if best_result is None:
        return []

    # --------------------------------------------------------
    # Convert OCR result
    # --------------------------------------------------------

    extracted_regions = []

    for bounding_box, text, confidence in best_result:

        text = text.strip()

        if not text:
            continue

        clean_box = []

        for point in bounding_box:

            clean_box.append([
                round(
                    float(point[0]) / scale,
                    2
                ),
                round(
                    float(point[1]) / scale,
                    2
                )
            ])

        extracted_regions.append({

            "text": text,

            "confidence": round(
                float(confidence),
                4
            ),

            "bounding_box": clean_box

        })

    return extracted_regions


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(text: str):

    if not text:
        return ""

    text = text.replace(
        "\n",
        " "
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# ============================================================
# FIND DATE
# ============================================================

def find_date(text: str) -> Optional[str]:

    if not text:
        return None

    patterns = [

        # DD/MM/YYYY
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{4}\b",

        # DD.MM.YYYY
        r"\b\d{1,2}\.\d{1,2}\.\d{4}\b",

        # YYYY/MM/DD
        r"\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b"

    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text
        )

        if match:
            return match.group()

    return None


# ============================================================
# STANDARDIZE DATE
# ============================================================

def standardize_date(
    date_text: Optional[str]
):

    if not date_text:
        return None

    formats = [

        "%d/%m/%Y",
        "%d-%m-%Y",
        "%d.%m.%Y",

        "%Y/%m/%d",
        "%Y-%m-%d"

    ]

    for fmt in formats:

        try:

            date_object = datetime.strptime(
                date_text,
                fmt
            )

            return date_object.strftime(
                "%Y-%m-%d"
            )

        except ValueError:

            continue

    return date_text


# ============================================================
# EXTRACT VALUE AFTER LABEL
# ============================================================

def extract_after_label(
    lines,
    labels
):

    for index, line in enumerate(lines):

        original_line = line.strip()

        if not original_line:
            continue

        upper_line = original_line.upper()

        for label in labels:

            label_upper = label.upper()

            # ------------------------------------------------
            # Example:
            #
            # NAME: MOHAMMED SOFIYA
            # NAME - MOHAMMED SOFIYA
            # DOB: 01/05/2006
            # ------------------------------------------------

            pattern = (
                r"^"
                + re.escape(label_upper)
                + r"\s*[:\-]?\s*(.+)$"
            )

            match = re.search(
                pattern,
                upper_line
            )

            if match:

                start_position = len(label)

                value = original_line[
                    start_position:
                ]

                value = value.lstrip(
                    " :-"
                )

                if value:

                    return value.strip()

            # ------------------------------------------------
            # Label followed by space
            # ------------------------------------------------

            if upper_line.startswith(
                label_upper + " "
            ):

                value = original_line[
                    len(label):
                ]

                value = value.strip(
                    " :-"
                )

                if value:

                    return value

            # ------------------------------------------------
            # Label on its own line
            # ------------------------------------------------

            if upper_line == label_upper:

                if index + 1 < len(lines):

                    next_line = lines[
                        index + 1
                    ].strip()

                    if next_line:

                        return next_line

    return None


# ============================================================
# EXTRACT GENDER
# ============================================================

def extract_gender(full_text):

    if not full_text:
        return None

    text = full_text.upper()

    if re.search(
        r"\bFEMALE\b",
        text
    ):

        return "FEMALE"

    if re.search(
        r"\bMALE\b",
        text
    ):

        return "MALE"

    if re.search(
        r"\bSEX\s*[:\-]?\s*F\b",
        text
    ):

        return "FEMALE"

    if re.search(
        r"\bSEX\s*[:\-]?\s*M\b",
        text
    ):

        return "MALE"

    return None


# ============================================================
# EXTRACT NATIONALITY
# ============================================================

def extract_nationality(full_text):

    if not full_text:
        return None

    text = full_text.upper()

    patterns = [

        r"NATIONALITY\s*[:\-]?\s*([A-Z]+)",

        r"NATIONALITY\s+([A-Z]+)"

    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text
        )

        if match:

            return match.group(1)

    return None


# ============================================================
# EXTRACT DOCUMENT NUMBER
# ============================================================

def extract_document_number(
    full_text,
    document_type
):

    if not full_text:
        return None

    text = full_text.upper()

    document_type = (
        document_type or "unknown"
    ).lower().strip()

    # --------------------------------------------------------
    # AADHAAR
    # --------------------------------------------------------

    if document_type in [
        "aadhaar",
        "aadhar",
        "id"
    ]:

        patterns = [

            r"\b(?:AADHAAR|AADHAR)\s*(?:NO|NUMBER)?\s*[:\-]?\s*(\d{4}\s?\d{4}\s?\d{4})",

            r"\b(\d{4}\s?\d{4}\s?\d{4})\b"

        ]

    # --------------------------------------------------------
    # PAN
    # --------------------------------------------------------

    elif document_type == "pan":

        patterns = [

            r"\bPAN\s*(?:NO|NUMBER)?\s*[:\-]?\s*([A-Z]{5}[0-9]{4}[A-Z])",

            r"\b([A-Z]{5}[0-9]{4}[A-Z])\b"

        ]

    # --------------------------------------------------------
    # PASSPORT
    # --------------------------------------------------------

    elif document_type == "passport":

        patterns = [

            r"\bPASSPORT\s*(?:NO|NUMBER)?\s*[:\-]?\s*([A-Z0-9]{6,12})",

            r"\b([A-Z][0-9]{7})\b"

        ]

    # --------------------------------------------------------
    # VOTER ID
    # --------------------------------------------------------

    elif document_type == "voter_id":

        patterns = [

            r"\b(?:VOTER|EPIC)\s*(?:ID|NO|NUMBER)?\s*[:\-]?\s*([A-Z]{3}[0-9]{7})",

            r"\b([A-Z]{3}[0-9]{7})\b"

        ]

    # --------------------------------------------------------
    # DRIVING LICENSE
    # --------------------------------------------------------

    elif document_type == "driving_license":

        patterns = [

            r"\b(?:DL|DRIVING\s+LICENSE)\s*(?:NO|NUMBER)?\s*[:\-]?\s*([A-Z]{2}[0-9]{2}[A-Z0-9]{4,15})"

        ]

    # --------------------------------------------------------
    # UNKNOWN
    # --------------------------------------------------------

    else:

        patterns = [

            r"\b(?:DOCUMENT|DOC|ID)\s*(?:NO|NUMBER)?\s*[:\-]?\s*([A-Z0-9\-]{5,20})"

        ]

    # --------------------------------------------------------
    # Search
    # --------------------------------------------------------

    for pattern in patterns:

        match = re.search(
            pattern,
            text
        )

        if match:

            return match.group(
                1
            ).replace(
                " ",
                ""
            )

    return None


# ============================================================
# EXTRACT NAME FROM OCR
# ============================================================

def extract_name(
    lines,
    document_type
):

    # --------------------------------------------------------
    # First try labelled name
    # --------------------------------------------------------

    name = extract_after_label(
        lines,
        [
            "NAME",
            "FULL NAME",
            "SURNAME",
            "GIVEN NAME"
        ]
    )

    if name:
        return name

    # --------------------------------------------------------
    # Aadhaar fallback
    #
    # Example OCR:
    #
    # Mohammed Sofiya
    # 6e85 36/DOB: 01/05/2006
    # FEMALE
    #
    # --------------------------------------------------------

    if document_type.lower() in [
        "aadhaar",
        "aadhar"
    ]:

        for line in lines:

            cleaned = line.strip()

            if not cleaned:
                continue

            upper = cleaned.upper()

            # Ignore obvious document text
            ignored_words = [

                "AADHAAR",
                "AADHAR",
                "DOB",
                "DATE",
                "BIRTH",
                "MALE",
                "FEMALE",
                "INDIA",
                "PROOF",
                "IDENTITY",
                "CITIZENSHIP",
                "AUTHENTICATION",
                "QR",
                "GOVERNMENT"

            ]

            if any(
                word in upper
                for word in ignored_words
            ):

                continue

            # Don't treat numbers as names
            if re.search(
                r"\d",
                cleaned
            ):

                continue

            # Name should contain at least two words
            words = cleaned.split()

            if len(words) < 2:
                continue

            # Keep only alphabetic words
            if all(
                re.fullmatch(
                    r"[A-Za-z]+",
                    word
                )
                for word in words
            ):

                # Reasonable length
                if len(cleaned) <= 60:

                    return cleaned

    return None


# ============================================================
# EXTRACT DOB FROM OCR
# ============================================================

def extract_dob(
    lines,
    full_text
):

    # --------------------------------------------------------
    # First try normal label extraction
    # --------------------------------------------------------

    dob_text = extract_after_label(
        lines,
        [
            "DATE OF BIRTH",
            "DATE OF BIRTH:",
            "DOB",
            "BIRTH DATE"
        ]
    )

    if dob_text:

        dob_found = find_date(
            dob_text
        )

        if dob_found:

            return standardize_date(
                dob_found
            )

    # --------------------------------------------------------
    # Search complete OCR text
    #
    # Handles:
    #
    # DOB: 01/05/2006
    # xxxxx/DOB: 01/05/2006
    # DATE OF BIRTH: 01/05/2006
    # --------------------------------------------------------

    patterns = [

        r"\bDOB\s*[:\-]?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{4})",

        r"\bDATE\s+OF\s+BIRTH\s*[:\-]?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{4})",

        r"\bDOB\s*[:\-]?\s*(\d{1,2}\.\d{1,2}\.\d{4})",

        r"\bDATE\s+OF\s+BIRTH\s*[:\-]?\s*(\d{1,2}\.\d{1,2}\.\d{4})"

    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            full_text,
            re.IGNORECASE
        )

        if match:

            return standardize_date(
                match.group(1)
            )

    return None


# ============================================================
# EXTRACT EXPIRY DATE
# ============================================================

def extract_expiry_date(lines):

    expiry_text = extract_after_label(
        lines,
        [
            "DATE OF EXPIRY",
            "EXPIRY DATE",
            "EXPIRY",
            "VALID UNTIL",
            "VALIDITY"
        ]
    )

    if expiry_text:

        expiry_found = find_date(
            expiry_text
        )

        if expiry_found:

            return standardize_date(
                expiry_found
            )

    return None


# ============================================================
# EXTRACT ISSUE DATE
# ============================================================

def extract_issue_date(lines):

    issue_text = extract_after_label(
        lines,
        [
            "DATE OF ISSUE",
            "ISSUE DATE",
            "ISSUED ON"
        ]
    )

    if issue_text:

        issue_found = find_date(
            issue_text
        )

        if issue_found:

            return standardize_date(
                issue_found
            )

    return None


# ============================================================
# EXTRACT ADDRESS
# ============================================================

def extract_address(lines):

    return extract_after_label(
        lines,
        [
            "ADDRESS",
            "RESIDENTIAL ADDRESS",
            "PERMANENT ADDRESS"
        ]
    )


# ============================================================
# MAIN INFORMATION EXTRACTION
# ============================================================

def extract_information(
    ocr_regions,
    document_type
):

    # --------------------------------------------------------
    # Prepare OCR lines
    # --------------------------------------------------------

    lines = [

        item["text"].strip()

        for item in ocr_regions

        if item.get("text")
        and item["text"].strip()

    ]

    # --------------------------------------------------------
    # Full OCR text
    # --------------------------------------------------------

    full_text = "\n".join(
        lines
    )

    # --------------------------------------------------------
    # NAME
    # --------------------------------------------------------

    name = extract_name(
        lines,
        document_type
    )

    # --------------------------------------------------------
    # DATE OF BIRTH
    # --------------------------------------------------------

    dob = extract_dob(
        lines,
        full_text
    )

    # --------------------------------------------------------
    # ISSUE DATE
    # --------------------------------------------------------

    issue_date = extract_issue_date(
        lines
    )

    # --------------------------------------------------------
    # EXPIRY DATE
    # --------------------------------------------------------

    expiry_date = extract_expiry_date(
        lines
    )

    # --------------------------------------------------------
    # ADDRESS
    # --------------------------------------------------------

    address = extract_address(
        lines
    )

    # --------------------------------------------------------
    # DOCUMENT NUMBER
    # --------------------------------------------------------

    document_number = extract_document_number(
        full_text,
        document_type
    )

    # --------------------------------------------------------
    # GENDER
    # --------------------------------------------------------

    gender = extract_gender(
        full_text
    )

    # --------------------------------------------------------
    # NATIONALITY
    # --------------------------------------------------------

    nationality = extract_nationality(
        full_text
    )

    # --------------------------------------------------------
    # OCR CONFIDENCE
    # --------------------------------------------------------

    if ocr_regions:

        confidence_values = [

            float(item["confidence"])

            for item in ocr_regions

        ]

        average_confidence = (

            sum(confidence_values)
            / len(confidence_values)

        )

    else:

        average_confidence = 0.0

    # --------------------------------------------------------
    # RETURN STRUCTURED RESULT
    # --------------------------------------------------------

    return {

        "document_type": document_type,

        "personal_information": {

            "name": name,

            "date_of_birth": dob,

            "gender": gender,

            "nationality": nationality

        },

        "document_information": {

            "document_number": document_number,

            "issue_date": issue_date,

            "expiry_date": expiry_date

        },

        "address": address,

        "ocr_information": {

            "average_confidence": round(
                average_confidence,
                4
            ),

            "total_text_regions": len(
                ocr_regions
            )

        },

        "raw_text": full_text,

        "ocr_regions": ocr_regions

    }


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/")
def home():

    return {

        "status": "running",

        "module": "OCR & Information Extraction",

        "message":
            "Ready to receive a document image."

    }


# ============================================================
# OCR API ENDPOINT
# ============================================================

@app.post("/ocr")
async def process_document(
    file: UploadFile = File(...),
    document_type: str = Form("unknown")
):

    # --------------------------------------------------------
    # Allowed image extensions
    # --------------------------------------------------------

    allowed_extensions = {

        ".jpg",
        ".jpeg",
        ".png",
        ".bmp",
        ".webp"

    }

    filename = file.filename or ""

    extension = os.path.splitext(
        filename
    )[1].lower()

    if extension not in allowed_extensions:

        raise HTTPException(

            status_code=400,

            detail=(
                "Unsupported file type. "
                "Please send JPG, JPEG, PNG, BMP or WEBP."
            )

        )

    temporary_file = None

    try:

        # ----------------------------------------------------
        # Create temporary file
        # ----------------------------------------------------

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=extension
        ) as temp_file:

            temporary_file = temp_file.name

            content = await file.read()

            temp_file.write(
                content
            )

        # ----------------------------------------------------
        # Run OCR
        # ----------------------------------------------------

        ocr_regions = perform_ocr(
            temporary_file
        )

        if not ocr_regions:

            raise HTTPException(

                status_code=422,

                detail=(
                    "No readable text was detected "
                    "in the document."
                )

            )

        # ----------------------------------------------------
        # Extract information
        # ----------------------------------------------------

        result = extract_information(
            ocr_regions,
            document_type
        )

        # ----------------------------------------------------
        # Module information
        # ----------------------------------------------------

        result["module"] = (
            "Person 2 - OCR & Information Extraction"
        )

        result["status"] = "success"

        return result

    finally:

        # ----------------------------------------------------
        # Delete temporary file
        # ----------------------------------------------------

        if (
            temporary_file
            and os.path.exists(
                temporary_file
            )
        ):

            os.remove(
                temporary_file
            )


# ============================================================
# START SERVER
# ============================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(

        "ocr.ocr:app",

        host="127.0.0.1",

        port=8000,

        reload=True

    )