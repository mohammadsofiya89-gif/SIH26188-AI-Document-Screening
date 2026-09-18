from flask import Flask, render_template, request, jsonify
import os
import requests

from analysis.analyzer import DocumentAnalyzer
from verification.verify import verify_identity


app = Flask(__name__)


# Folder where uploaded documents will be stored
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# Jahnavi's OCR API
OCR_URL = "http://127.0.0.1:8000/ocr"


# Document analyzer
analyzer = DocumentAnalyzer()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload_document():

    # Check whether a file was uploaded
    if "file" not in request.files:
        return jsonify({
            "success": False,
            "error": "No file uploaded"
        }), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({
            "success": False,
            "error": "No file selected"
        }), 400

    # Save uploaded file
    file_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(file_path)

    # Get document type from frontend
    document_type = request.form.get(
        "document_type",
        "unknown"
    )

    try:

        # Send document to OCR API
        with open(file_path, "rb") as document:

            response = requests.post(
                OCR_URL,
                files={
                    "file": (
                        file.filename,
                        document,
                        file.content_type
                    )
                },
                data={
                    "document_type": document_type
                }
            )

        # Check OCR response
        if response.status_code == 200:

            ocr_result = response.json()

            # ---------------------------------
            # 1. Run document analysis
            # ---------------------------------

            analysis_result = analyzer.analyze_document(
                file_path,
                ocr_result,
                document_type
            )

            # ---------------------------------
            # 2. Run identity verification
            # ---------------------------------

            verification_result = verify_identity(
                ocr_result,
                document_type
            )

            # ---------------------------------
            # 3. Return complete result
            # ---------------------------------

            return jsonify({

                "success": True,

                "message":
                    "Document processed successfully",

                "ocr_result":
                    ocr_result,

                "analysis_result":
                    analysis_result,

                "verification_result":
                    verification_result

            })

        else:

            return jsonify({
                "success": False,
                "error": "OCR processing failed",
                "ocr_response": response.text
            }), 500

    except requests.exceptions.ConnectionError:

        return jsonify({
            "success": False,
            "error": "OCR server is not running"
        }), 500

    except Exception as e:

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


if __name__ == "__main__":
    app.run(
        debug=True,
        port=5000
    )