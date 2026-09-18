import json
import os

from .verification_utils import (
    normalize_text,
    normalize_id,
    check_id_format,
    compare_values
)


def load_mock_database():
    database_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "database",
        "mock_database.json"
    )

    with open(database_path, "r", encoding="utf-8") as file:
        return json.load(file)


def find_matching_record(document_number, database):
    normalized_id = normalize_id(document_number)

    if not normalized_id:
        return None

    for record in database:
        database_id = normalize_id(
            record.get("document_number", "")
        )

        if normalized_id == database_id:
            return record

    return None


def find_record_by_name_and_dob(name, date_of_birth, database):
    normalized_name = normalize_text(name)
    normalized_dob = normalize_text(date_of_birth)

    if not normalized_name or not normalized_dob:
        return None

    for record in database:
        database_name = normalize_text(
            record.get("name", "")
        )

        database_dob = normalize_text(
            record.get("date_of_birth", "")
        )

        if (
            normalized_name == database_name
            and normalized_dob == database_dob
        ):
            return record

    return None


def find_record_by_name(name, database):
    normalized_name = normalize_text(name)

    if not normalized_name:
        return None

    for record in database:
        database_name = normalize_text(
            record.get("name", "")
        )

        if normalized_name == database_name:
            return record

    return None


def verify_identity(ocr_data, document_type="Aadhaar"):

    database = load_mock_database()

    personal_info = ocr_data.get(
        "personal_information", {}
    )

    document_info = ocr_data.get(
        "document_information", {}
    )

    # -----------------------------------------
    # Extract information from uploaded document
    # -----------------------------------------

    ocr_name = personal_info.get("name", "")
    ocr_dob = personal_info.get("date_of_birth", "")
    ocr_gender = personal_info.get("gender", "")
    ocr_id = document_info.get("document_number", "")

    # -----------------------------------------
    # Document number format check
    # -----------------------------------------

    id_format_match = check_id_format(
        ocr_id,
        document_type
    )

    # -----------------------------------------
    # Find possible database record
    # -----------------------------------------

    database_record = None
    verification_method = "NONE"

    # First: document number
    if ocr_id:
        database_record = find_matching_record(
            ocr_id,
            database
        )

        if database_record:
            verification_method = "DOCUMENT_NUMBER"

    # Second: name + DOB
    if database_record is None:
        database_record = find_record_by_name_and_dob(
            ocr_name,
            ocr_dob,
            database
        )

        if database_record:
            verification_method = "NAME_AND_DOB"

    # Third: name only
    if database_record is None:
        database_record = find_record_by_name(
            ocr_name,
            database
        )

        if database_record:
            verification_method = "NAME_ONLY"

    # -----------------------------------------
    # Individual verification checks
    # -----------------------------------------

    name_match = False
    dob_match = False
    gender_match = False
    id_match = False

    name_checked = False
    dob_checked = False
    gender_checked = False
    id_checked = False

    if database_record:

        # Name
        if ocr_name and database_record.get("name"):
            name_checked = True

            name_match = compare_values(
                ocr_name,
                database_record.get("name")
            )

        # Date of birth
        if ocr_dob and database_record.get("date_of_birth"):
            dob_checked = True

            dob_match = compare_values(
                ocr_dob,
                database_record.get("date_of_birth")
            )

        # Gender
        if ocr_gender and database_record.get("gender"):
            gender_checked = True

            gender_match = compare_values(
                ocr_gender,
                database_record.get("gender")
            )

        # Document number
        if ocr_id and database_record.get("document_number"):
            id_checked = True

            id_match = (
                normalize_id(ocr_id)
                ==
                normalize_id(
                    database_record.get("document_number")
                )
            )

    # -----------------------------------------
    # Determine overall verification status
    # -----------------------------------------

    if database_record is None:

        status = "NOT_FOUND"

        message = (
            "No matching identity record was found "
            "in the demo database."
        )

    elif (
        name_checked
        and dob_checked
        and name_match
        and dob_match
        and id_checked
        and id_match
    ):

        status = "VERIFIED"

        message = (
            "Identity information matched "
            "the demo database."
        )

    else:

        status = "MISMATCH"

        message = (
            "One or more identity fields do not "
            "match the demo database."
        )

    # -----------------------------------------
    # Suspicious indicators
    # -----------------------------------------

    suspicious_indicators = []

    if not id_format_match:
        suspicious_indicators.append(
            "Document number format is invalid"
        )

    if database_record is None:

        suspicious_indicators.append(
            "No matching identity record found "
            "in demo database"
        )

    else:

        if name_checked and not name_match:
            suspicious_indicators.append(
                "Name does not match demo database"
            )

        if dob_checked and not dob_match:
            suspicious_indicators.append(
                "Date of birth does not match "
                "demo database"
            )

        if gender_checked and not gender_match:
            suspicious_indicators.append(
                "Gender does not match demo database"
            )

        if id_checked and not id_match:
            suspicious_indicators.append(
                "Document number does not match "
                "demo database"
            )

    # -----------------------------------------
    # Return complete verification result
    # -----------------------------------------

    return {

        "verification_status": status,

        "verification_method": verification_method,

        "message": message,

        "checks": {

            "name_match": name_match,

            "date_of_birth_match": dob_match,

            "gender_match": gender_match,

            "document_number_match": id_match,

            "document_number_format": id_format_match,

            "database_match": database_record is not None

        },

        "checked": {

            "name": name_checked,

            "date_of_birth": dob_checked,

            "gender": gender_checked,

            "document_number": id_checked,

            "database": database_record is not None

        },

        "suspicious_indicators": suspicious_indicators,

        "ocr_data": {

            "name": ocr_name,

            "date_of_birth": ocr_dob,

            "gender": ocr_gender,

            "document_number": ocr_id

        },

        "database_data": database_record
    }


# -----------------------------------------
# Direct test
# -----------------------------------------

if __name__ == "__main__":

    test_data = {

        "personal_information": {

            "name": "Demo User",

            "date_of_birth": "01/01/2005",

            "gender": "FEMALE"

        },

        "document_information": {

            "document_number": "1234 5678 9012"

        }

    }

    result = verify_identity(
        test_data,
        "Aadhaar"
    )

    print(
        json.dumps(
            result,
            indent=4
        )
    )