import cv2
import re
import json
import os


class DocumentAnalyzer:

    def __init__(self, rules_path=None):
        if rules_path is None:
            rules_path = os.path.join(
                os.path.dirname(__file__),
                "rules.json"
            )

        with open(rules_path, "r") as file:
            self.rules = json.load(file)

    # --------------------------------------------------
    # 1. Image Quality Analysis
    # --------------------------------------------------

    def check_image_quality(self, image_path):
        image = cv2.imread(image_path)

        if image is None:
            return {
                "status": "ERROR",
                "anomalies": ["Unable to read document image"]
            }

        anomalies = []

        height, width = image.shape[:2]

        if width < 500 or height < 300:
            anomalies.append(
                "Document image resolution is unusually low"
            )

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        blur_value = cv2.Laplacian(
            gray,
            cv2.CV_64F
        ).var()

        if blur_value < 50:
            anomalies.append(
                "Document image appears blurred"
            )

        brightness = cv2.mean(gray)[0]

        if brightness < 50:
            anomalies.append(
                "Document image is too dark"
            )

        elif brightness > 220:
            anomalies.append(
                "Document image is overexposed"
            )

        return {
            "status": "PASS" if not anomalies else "WARNING",
            "anomalies": anomalies
        }

    # --------------------------------------------------
    # 2. Required Field Analysis
    # --------------------------------------------------

        # --------------------------------------------------
    # 2. Required Field Analysis
    # --------------------------------------------------

    def check_required_fields(self, ocr_data, document_type):

        anomalies = []

        required_fields = self.rules.get(
            "required_fields",
            {}
        )

        fields = required_fields.get(
            document_type.lower(),
            []
        )

        # Get structured information from OCR
        personal_info = ocr_data.get(
            "personal_information",
            {}
        )

        document_info = ocr_data.get(
            "document_information",
            {}
        )

        extracted_fields = {}

        extracted_fields["name"] = personal_info.get("name")
        extracted_fields["date_of_birth"] = personal_info.get("date_of_birth")
        extracted_fields["gender"] = personal_info.get("gender")
        extracted_fields["nationality"] = personal_info.get("nationality")

        extracted_fields["document_number"] = document_info.get(
            "document_number"
        )

        extracted_fields["issue_date"] = document_info.get(
            "issue_date"
        )

        extracted_fields["expiry_date"] = document_info.get(
            "expiry_date"
        )

        # Check whether each required field was actually extracted
        for field in fields:

            value = extracted_fields.get(field)

            if value is None or str(value).strip() == "":

                anomalies.append(
                    "Required field may be missing: "
                    + field
                )

        return {
            "status": "PASS" if not anomalies else "WARNING",
            "anomalies": anomalies
        }

    # --------------------------------------------------
    # 3. Date Consistency Analysis
    # --------------------------------------------------

    def check_date_consistency(
        self,
        ocr_data,
        document_type
    ):
        anomalies = []

        text = self._get_ocr_text(
            ocr_data
        )

        date_pattern = (
            r'\b'
            r'(0?[1-9]|[12][0-9]|3[01])'
            r'[-/]'
            r'(0?[1-9]|1[0-2])'
            r'[-/]'
            r'(19|20)\d{2}'
            r'\b'
        )

        dates = re.findall(
            date_pattern,
            text
        )

        if not dates:

            anomalies.append(
                "No valid date pattern detected"
            )

        return {
            "status": "PASS" if not anomalies else "WARNING",
            "anomalies": anomalies
        }

    # --------------------------------------------------
    # 4. Document Number Analysis
    # --------------------------------------------------

        # --------------------------------------------------
    # 4. Document Number Analysis
    # --------------------------------------------------

    def check_document_number(self, ocr_data, document_type):

        anomalies = []

        document_patterns = self.rules.get(
            "document_number_patterns",
            {}
        )

        pattern = document_patterns.get(
            document_type.lower()
        )

        if not pattern:
            return {
                "status": "NOT_CHECKED",
                "anomalies": []
            }

        # Prefer the structured OCR document number
        document_info = ocr_data.get(
            "document_information",
            {}
        )

        document_number = document_info.get(
            "document_number"
        )

        if document_number:

            # Remove spaces and other formatting characters
            normalized_number = re.sub(
                r"[\s-]",
                "",
                str(document_number)
            )

            if not re.fullmatch(
                pattern,
                normalized_number,
                re.IGNORECASE
            ):

                anomalies.append(
                    "Document number format does not match "
                    "the expected pattern"
                )

        else:

            anomalies.append(
                "Document number could not be extracted"
            )

        return {
            "status": "PASS" if not anomalies else "WARNING",
            "anomalies": anomalies
        }

    # --------------------------------------------------
    # 5. Duplicate Text Analysis
    # --------------------------------------------------

    def check_duplicate_text(self, ocr_data):

        anomalies = []

        text_items = self._get_ocr_items(
            ocr_data
        )

        normalized_text = []

        for item in text_items:

            value = item.strip().lower()

            if len(value) >= 3:
                normalized_text.append(value)

        duplicates = []

        for i in range(
            len(normalized_text)
        ):

            for j in range(
                i + 1,
                len(normalized_text)
            ):

                if normalized_text[i] == normalized_text[j]:

                    if normalized_text[i] not in duplicates:
                        duplicates.append(
                            normalized_text[i]
                        )

        if duplicates:

            anomalies.append(
                "Duplicate text detected: "
                + ", ".join(duplicates)
            )

        return {
            "status": "PASS" if not anomalies else "WARNING",
            "anomalies": anomalies
        }

    # --------------------------------------------------
    # 6. OCR Confidence Analysis
    # --------------------------------------------------

       # --------------------------------------------------
    # 6. OCR Confidence Analysis
    # --------------------------------------------------

    def check_ocr_confidence(self, ocr_data):

        anomalies = []

        confidence = self._get_ocr_confidence(
            ocr_data
        )

        if confidence is None:

            return {
                "status": "NOT_CHECKED",
                "anomalies": []
            }

        if confidence < 0.30:

            anomalies.append(
                "OCR confidence is very low"
            )

        elif confidence < 0.50:

            anomalies.append(
                "OCR confidence is below normal"
            )

        return {
            "status": "PASS" if not anomalies else "WARNING",
            "anomalies": anomalies,
            "confidence": confidence
        }

    # --------------------------------------------------
    # 7. Layout Analysis
    # --------------------------------------------------

    def check_layout(
        self,
        ocr_data
    ):
        anomalies = []

        boxes = self._get_ocr_boxes(
            ocr_data
        )

        if len(boxes) < 3:

            return {
                "status": "NOT_CHECKED",
                "anomalies": []
            }

        x_positions = []

        for box in boxes:

            if len(box) >= 4:

                x_positions.append(
                    box[0][0]
                )

        if len(x_positions) >= 3:

            minimum = min(x_positions)
            maximum = max(x_positions)

            if maximum - minimum < 30:

                anomalies.append(
                    "Unusual text alignment detected"
                )

        return {
            "status": "PASS" if not anomalies else "WARNING",
            "anomalies": anomalies
        }

    # --------------------------------------------------
    # 8. Possible Image Tampering Analysis
    # --------------------------------------------------

    def check_possible_tampering(
        self,
        image_path
    ):
        image = cv2.imread(
            image_path
        )

        if image is None:

            return {
                "status": "ERROR",
                "anomalies": [
                    "Unable to read document image"
                ]
            }

        anomalies = []

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        edges = cv2.Canny(
            gray,
            100,
            200
        )

        contours, hierarchy = cv2.findContours(
            edges,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        suspicious_regions = 0

        for contour in contours:

            x, y, w, h = cv2.boundingRect(
                contour
            )

            if (
                5 <= w <= 100
                and
                5 <= h <= 100
            ):

                suspicious_regions += 1

        if suspicious_regions > 300:

            anomalies.append(
                "Unusual concentration of small image regions detected; manual review recommended"
            )

        return {
            "status": "PASS" if not anomalies else "WARNING",
            "anomalies": anomalies
        }

    # --------------------------------------------------
    # 9. Risk Score Calculation
    # --------------------------------------------------

        # --------------------------------------------------
    # 9. Risk Score Calculation
    # --------------------------------------------------

    def calculate_risk_score(self, anomalies):

        score = 0

        weights = self.rules.get(
            "risk_weights",
            {}
        )

        for anomaly in anomalies:

            text = anomaly.lower()

            # Missing required fields
            if "required field" in text:

                score += weights.get(
                    "missing",
                    0
                )

            # Date problems
            elif (
                "date" in text
                or
                "no valid date" in text
            ):

                score += weights.get(
                    "inconsistent",
                    0
                )

            # Document number problems
            elif "document number" in text:

                score += weights.get(
                    "invalid",
                    0
                )

            # Duplicate text
            elif "duplicate" in text:

                score += weights.get(
                    "duplicate",
                    0
                )

            # Layout problems
            elif (
                "alignment" in text
                or
                "layout" in text
            ):

                score += weights.get(
                    "layout",
                    0
                )

            # Image quality problems
            elif "blurred" in text:

                score += weights.get(
                    "blur",
                    0
                )

            elif "dark" in text or "overexposed" in text:

                score += weights.get(
                    "brightness",
                    0
                )

            elif "resolution" in text:

                score += weights.get(
                    "resolution",
                    0
                )

            # OCR confidence
            elif "ocr confidence" in text:

                score += weights.get(
                    "low_confidence",
                    0
                )

            # Possible tampering
            elif (
                "tampering" in text
                or
                "image regions" in text
            ):

                score += weights.get(
                    "tampering",
                    0
                )

        return min(score, 100)

    # --------------------------------------------------
    # 10. Risk Classification
    # --------------------------------------------------

    def classify_risk(
        self,
        risk_score
    ):
        levels = self.rules.get(
            "risk_levels",
            {}
        )

        low_limit = levels.get(
            "low",
            30
        )

        medium_limit = levels.get(
            "medium",
            60
        )

        if risk_score < low_limit:

            return "LOW RISK"

        elif risk_score < medium_limit:

            return "MEDIUM RISK"

        else:

            return "HIGH RISK"

    # --------------------------------------------------
    # 11. Complete Document Analysis
    # --------------------------------------------------

    def analyze_document(
        self,
        image_path,
        ocr_data,
        document_type
    ):
        all_anomalies = []

        results = {}

        image_quality = self.check_image_quality(
            image_path
        )

        results["image_quality"] = image_quality

        all_anomalies.extend(
            image_quality["anomalies"]
        )

        required_fields = self.check_required_fields(
            ocr_data,
            document_type
        )

        results["required_fields"] = required_fields

        all_anomalies.extend(
            required_fields["anomalies"]
        )

        date_check = self.check_date_consistency(
            ocr_data,
            document_type
        )

        results["date_consistency"] = date_check

        all_anomalies.extend(
            date_check["anomalies"]
        )

        document_number = self.check_document_number(
            ocr_data,
            document_type
        )

        results["document_number"] = document_number

        all_anomalies.extend(
            document_number["anomalies"]
        )

        duplicate_text = self.check_duplicate_text(
            ocr_data
        )

        results["duplicate_text"] = duplicate_text

        all_anomalies.extend(
            duplicate_text["anomalies"]
        )

        ocr_confidence = self.check_ocr_confidence(
            ocr_data
        )

        results["ocr_confidence"] = ocr_confidence

        all_anomalies.extend(
            ocr_confidence["anomalies"]
        )

        layout = self.check_layout(
            ocr_data
        )

        results["layout"] = layout

        all_anomalies.extend(
            layout["anomalies"]
        )

        tampering = self.check_possible_tampering(
            image_path
        )

        results["possible_tampering"] = tampering

        all_anomalies.extend(
            tampering["anomalies"]
        )

        risk_score = self.calculate_risk_score(
            all_anomalies
        )

        risk_level = self.classify_risk(
            risk_score
        )

        results["risk_score"] = risk_score
        results["risk_level"] = risk_level
        results["anomalies"] = all_anomalies
        results["document_type"] = document_type

        return results

    # --------------------------------------------------
    # Helper: Get OCR Text
    # --------------------------------------------------

    def _get_ocr_text(
        self,
        ocr_data
    ):
        text_items = self._get_ocr_items(
            ocr_data
        )

        return " ".join(
            text_items
        )

    # --------------------------------------------------
    # Helper: Get OCR Items
    # --------------------------------------------------

        # --------------------------------------------------
    # Helper: Get OCR Items
    # --------------------------------------------------

    def _get_ocr_items(self, ocr_data):
        text_items = []

        if isinstance(ocr_data, dict):

            # Jahnavi's OCR output
            if "ocr_regions" in ocr_data:
                for item in ocr_data["ocr_regions"]:
                    if isinstance(item, dict) and "text" in item:
                        text_items.append(str(item["text"]))

            elif "raw_text" in ocr_data:
                text_items.append(str(ocr_data["raw_text"]))

            elif "text" in ocr_data:
                if isinstance(ocr_data["text"], list):
                    text_items.extend(
                        [str(x) for x in ocr_data["text"]]
                    )
                else:
                    text_items.append(str(ocr_data["text"]))

        elif isinstance(ocr_data, list):

            for item in ocr_data:

                if isinstance(item, str):
                    text_items.append(item)

                elif isinstance(item, dict) and "text" in item:
                    text_items.append(str(item["text"]))

                elif isinstance(item, tuple) and len(item) >= 2:
                    text_items.append(str(item[1]))

        return text_items


    # --------------------------------------------------
    # Helper: Get OCR Confidence
    # --------------------------------------------------

    def _get_ocr_confidence(self, ocr_data):
        confidence_values = []

        if isinstance(ocr_data, dict):

            if "ocr_information" in ocr_data:
                confidence = ocr_data["ocr_information"].get(
                    "average_confidence"
                )

                if confidence is not None:
                    return float(confidence)

            if "confidence" in ocr_data:
                return float(ocr_data["confidence"])

            if "ocr_regions" in ocr_data:
                for item in ocr_data["ocr_regions"]:

                    if isinstance(item, dict):
                        if "confidence" in item:
                            confidence_values.append(
                                float(item["confidence"])
                            )

        elif isinstance(ocr_data, list):

            for item in ocr_data:

                if isinstance(item, dict):
                    if "confidence" in item:
                        confidence_values.append(
                            float(item["confidence"])
                        )

                elif isinstance(item, tuple):
                    if len(item) >= 3:
                        confidence_values.append(
                            float(item[2])
                        )

        if not confidence_values:
            return None

        return sum(confidence_values) / len(confidence_values)


    # --------------------------------------------------
    # Helper: Get OCR Bounding Boxes
    # --------------------------------------------------

    def _get_ocr_boxes(self, ocr_data):
        boxes = []

        if isinstance(ocr_data, dict):

            if "ocr_regions" in ocr_data:

                for item in ocr_data["ocr_regions"]:

                    if not isinstance(item, dict):
                        continue

                    if "bounding_box" in item:
                        boxes.append(item["bounding_box"])

                    elif "box" in item:
                        boxes.append(item["box"])

                    elif "bbox" in item:
                        boxes.append(item["bbox"])

        elif isinstance(ocr_data, list):

            for item in ocr_data:

                if isinstance(item, dict):

                    if "bounding_box" in item:
                        boxes.append(item["bounding_box"])

                    elif "box" in item:
                        boxes.append(item["box"])

                    elif "bbox" in item:
                        boxes.append(item["bbox"])

                elif isinstance(item, tuple):

                    if len(item) >= 1:
                        boxes.append(item[0])

        return boxes