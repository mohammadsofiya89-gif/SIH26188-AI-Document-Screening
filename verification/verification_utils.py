import re


def normalize_text(value):
    """
    Normalize text before comparison.

    Removes extra spaces and converts text to uppercase.
    """
    if value is None:
        return ""

    value = str(value).strip().upper()
    value = re.sub(r"\s+", " ", value)

    return value


def normalize_id(value):
    """
    Normalize document IDs by removing spaces and hyphens.
    """
    if value is None:
        return ""

    return re.sub(r"[\s-]", "", str(value).upper())


def check_id_format(document_id, document_type="Aadhaar"):
    """
    Check whether the document number follows
    the expected format.
    """

    document_id = normalize_id(document_id)

    if not document_id:
        return False

    patterns = {
        "aadhaar": r"^[0-9]{12}$",
        "pan": r"^[A-Z]{5}[0-9]{4}[A-Z]$",
        "passport": r"^[A-Z][0-9]{7}$"
    }

    pattern = patterns.get(document_type.lower())

    if not pattern:
        return True

    return bool(re.fullmatch(pattern, document_id))


def compare_values(value1, value2):
    """
    Compare two values after normalization.
    """

    value1 = normalize_text(value1)
    value2 = normalize_text(value2)

    return value1 == value2