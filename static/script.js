// =====================================================
// ELEMENTS
// =====================================================

const fileInput =
    document.getElementById("fileInput");

const previewContainer =
    document.getElementById("previewContainer");

const previewImage =
    document.getElementById("previewImage");

const rotateBtn =
    document.getElementById("rotateBtn");

const resizeBtn =
    document.getElementById("resizeBtn");

const checkBtn =
    document.getElementById("checkBtn");

const uploadBtn =
    document.getElementById("uploadBtn");

const qualityMessage =
    document.getElementById("qualityMessage");

const status =
    document.getElementById("status");

let selectedFile = null;
let rotation = 0;


// =====================================================
// FILE SELECTION
// =====================================================

fileInput.addEventListener("change", function () {

    const file = this.files[0];

    if (!file) {
        return;
    }

    const allowedTypes = [
        "image/jpeg",
        "image/png",
        "application/pdf"
    ];

    // -------------------------------------------------
    // File type validation
    // -------------------------------------------------

    if (!allowedTypes.includes(file.type)) {

        alert(
            "Please upload JPG, PNG or PDF file."
        );

        fileInput.value = "";

        return;
    }


    // -------------------------------------------------
    // File size validation
    // -------------------------------------------------

    if (file.size > 10 * 1024 * 1024) {

        alert(
            "File size should be less than 10 MB."
        );

        fileInput.value = "";

        return;
    }


    selectedFile = file;

    rotation = 0;


    // =================================================
    // PDF PREVIEW
    // =================================================

    if (file.type === "application/pdf") {

        previewContainer.style.display = "block";

        previewImage.style.display = "none";

        previewContainer.querySelector("h3").innerText =
            "PDF Selected: " + file.name;

        status.innerText =
            "PDF document selected successfully.";

        qualityMessage.innerText = "";
    }


    // =================================================
    // IMAGE PREVIEW
    // =================================================

    else {

        previewContainer.style.display = "block";

        previewImage.style.display = "block";

        previewContainer.querySelector("h3").innerText =
            "Document Preview";


        const reader =
            new FileReader();


        reader.onload = function (event) {

            previewImage.src =
                event.target.result;

            previewImage.style.transform =
                "rotate(0deg)";

            previewImage.style.maxWidth =
                "100%";

            previewImage.style.height =
                "auto";

            previewImage.style.display =
                "block";

            previewContainer.style.display =
                "block";
        };


        reader.onerror = function () {

            alert(
                "Could not preview the selected image."
            );
        };


        reader.readAsDataURL(file);


        status.innerText =
            "Document selected successfully.";

        qualityMessage.innerText = "";
    }


    // -------------------------------------------------
    // Reset old result
    // -------------------------------------------------

    const analysisResult =
        document.getElementById(
            "analysisResult"
        );

    if (analysisResult) {

        analysisResult.style.display =
            "none";
    }
});


// =====================================================
// ROTATE IMAGE
// =====================================================

rotateBtn.addEventListener(
    "click",
    function () {

        if (!selectedFile) {

            alert(
                "Please upload a document first."
            );

            return;
        }


        if (
            selectedFile.type ===
            "application/pdf"
        ) {

            alert(
                "Rotation is available for images."
            );

            return;
        }


        if (!previewImage.src) {

            alert(
                "Image preview is not available."
            );

            return;
        }


        const image =
            new Image();


        image.onload = function () {

            const canvas =
                document.createElement(
                    "canvas"
                );

            const ctx =
                canvas.getContext("2d");


            // -----------------------------------------
            // Rotate 90 degrees
            // -----------------------------------------

            canvas.width =
                image.height;

            canvas.height =
                image.width;


            ctx.translate(
                canvas.width / 2,
                canvas.height / 2
            );


            ctx.rotate(
                90 * Math.PI / 180
            );


            ctx.drawImage(
                image,
                -image.width / 2,
                -image.height / 2
            );


            // -----------------------------------------
            // Convert canvas to file
            // -----------------------------------------

            canvas.toBlob(
                function (blob) {

                    if (!blob) {

                        alert(
                            "Could not rotate image."
                        );

                        return;
                    }


                    selectedFile =
                        new File(
                            [blob],
                            "rotated_document.jpg",
                            {
                                type:
                                    "image/jpeg"
                            }
                        );


                    // ---------------------------------
                    // Update preview
                    // ---------------------------------

                    const objectURL =
                        URL.createObjectURL(
                            blob
                        );

                    previewImage.src =
                        objectURL;

                    previewImage.style.display =
                        "block";

                    previewContainer.style.display =
                        "block";


                    rotation += 90;


                    status.innerText =
                        "Image rotated successfully. " +
                        "The rotated image will be sent to the backend.";

                },
                "image/jpeg",
                0.95
            );
        };


        image.onerror = function () {

            alert(
                "Could not load image for rotation."
            );
        };


        image.src =
            previewImage.src;
    }
);


// =====================================================
// RESIZE IMAGE
// =====================================================

resizeBtn.addEventListener(
    "click",
    function () {

        if (!selectedFile) {

            alert(
                "Please upload a document first."
            );

            return;
        }


        if (
            selectedFile.type ===
            "application/pdf"
        ) {

            alert(
                "Resize is available for images."
            );

            return;
        }


        if (!previewImage.src) {

            alert(
                "Image preview is not available."
            );

            return;
        }


        const canvas =
            document.createElement(
                "canvas"
            );

        const image =
            new Image();


        image.onload = function () {

            const maxWidth =
                1200;

            let width =
                image.width;

            let height =
                image.height;


            // -----------------------------------------
            // Resize only if wider than 1200px
            // -----------------------------------------

            if (width > maxWidth) {

                height =
                    height *
                    (maxWidth / width);

                width =
                    maxWidth;
            }


            canvas.width =
                width;

            canvas.height =
                height;


            const ctx =
                canvas.getContext(
                    "2d"
                );


            ctx.drawImage(
                image,
                0,
                0,
                width,
                height
            );


            // -----------------------------------------
            // Convert to file
            // -----------------------------------------

            canvas.toBlob(
                function (blob) {

                    if (!blob) {

                        alert(
                            "Could not resize image."
                        );

                        return;
                    }


                    selectedFile =
                        new File(
                            [blob],
                            "clean_document.jpg",
                            {
                                type:
                                    "image/jpeg"
                            }
                        );


                    // ---------------------------------
                    // Update preview
                    // ---------------------------------

                    const objectURL =
                        URL.createObjectURL(
                            blob
                        );

                    previewImage.src =
                        objectURL;

                    previewImage.style.display =
                        "block";

                    previewContainer.style.display =
                        "block";


                    status.innerText =
                        "Image resized successfully.";

                },
                "image/jpeg",
                0.90
            );
        };


        image.onerror = function () {

            alert(
                "Could not load image for resizing."
            );
        };


        image.src =
            previewImage.src;
    }
);


// =====================================================
// IMAGE QUALITY CHECK
// =====================================================

checkBtn.addEventListener(
    "click",
    function () {

        if (!selectedFile) {

            alert(
                "Please upload a document first."
            );

            return;
        }


        // ---------------------------------------------
        // PDF
        // ---------------------------------------------

        if (
            selectedFile.type ===
            "application/pdf"
        ) {

            qualityMessage.innerText =
                "✓ PDF format accepted.";

            return;
        }


        if (!previewImage.src) {

            qualityMessage.innerText =
                "⚠️ Image preview is not available.";

            return;
        }


        const image =
            new Image();


        image.onload = function () {

            const width =
                image.width;

            const height =
                image.height;


            if (
                width < 600 ||
                height < 400
            ) {

                qualityMessage.innerText =
                    "⚠️ Low image resolution. " +
                    "Please upload a clearer document.";

            }

            else {

                qualityMessage.innerText =
                    "✓ Image quality is acceptable.";
            }
        };


        image.onerror = function () {

            qualityMessage.innerText =
                "⚠️ Could not check image quality.";
        };


        image.src =
            previewImage.src;
    }
);


// =====================================================
// SEND DOCUMENT TO BACKEND
// =====================================================

uploadBtn.addEventListener(
    "click",
    async function () {

        if (!selectedFile) {

            alert(
                "Please select a document."
            );

            return;
        }


        const documentType =
            document.getElementById(
                "documentType"
            ).value;


        if (!documentType) {

            alert(
                "Please select document type."
            );

            return;
        }


        // =================================================
        // CREATE FORM DATA
        // =================================================

        const formData =
            new FormData();


        // Flask expects "file"
        formData.append(
            "file",
            selectedFile
        );


        formData.append(
            "document_type",
            documentType
        );


        status.innerText =
            "Sending document to backend...";


        uploadBtn.disabled =
            true;


        try {

            // =================================================
            // SEND TO FLASK
            // =================================================

            const response =
                await fetch(
                    "http://127.0.0.1:5000/upload",
                    {
                        method: "POST",
                        body: formData
                    }
                );


            const result =
                await response.json();


            console.log(
                "FULL BACKEND RESULT:",
                result
            );


            // =================================================
            // BACKEND ERROR
            // =================================================

            if (!response.ok ||
                !result.success) {

                status.innerText =
                    result.error ||
                    "Document processing failed.";

                return;
            }


            // =================================================
            // OCR RESULT
            // =================================================

            const ocr =
                result.ocr_result || {};


            const personalInfo =
                ocr.personal_information || {};


            const documentInfo =
                ocr.document_information || {};


            // -----------------------------------------------
            // Name
            // -----------------------------------------------

            const extractedName =
                document.getElementById(
                    "extractedName"
                );

            if (extractedName) {

                extractedName.innerText =
                    personalInfo.name ||
                    "Not extracted";
            }


            // -----------------------------------------------
            // Date of Birth
            // -----------------------------------------------

            const extractedDob =
                document.getElementById(
                    "extractedDob"
                );

            if (extractedDob) {

                extractedDob.innerText =
                    personalInfo.date_of_birth ||
                    "Not extracted";
            }


            // -----------------------------------------------
            // Gender
            // -----------------------------------------------

            const extractedGender =
                document.getElementById(
                    "extractedGender"
                );

            if (extractedGender) {

                extractedGender.innerText =
                    personalInfo.gender ||
                    "Not extracted";
            }


            // -----------------------------------------------
            // Document Number
            // -----------------------------------------------

            const extractedDocumentNumber =
                document.getElementById(
                    "extractedDocumentNumber"
                );

            if (extractedDocumentNumber) {

                extractedDocumentNumber.innerText =
                    documentInfo.document_number ||
                    "Not extracted";
            }


            // =================================================
            // SHOW ANALYSIS RESULT
            // =================================================

            if (result.analysis_result) {

                const analysis =
                    result.analysis_result;


                const analysisResult =
                    document.getElementById(
                        "analysisResult"
                    );


                if (analysisResult) {

                    analysisResult.style.display =
                        "block";
                }


                // ---------------------------------------------
                // Risk Score
                // ---------------------------------------------

                const riskScore =
                    document.getElementById(
                        "riskScore"
                    );


                if (riskScore) {

                    riskScore.innerText =
                        analysis.risk_score ??
                        "N/A";
                }


                // ---------------------------------------------
                // Risk Level
                // ---------------------------------------------

                const riskLevel =
                    document.getElementById(
                        "riskLevel"
                    );


                if (riskLevel) {

                    riskLevel.innerText =
                        analysis.risk_level ??
                        "N/A";
                }


                // ---------------------------------------------
                // Suspicious Indicators
                // ---------------------------------------------

                const anomaliesList =
                    document.getElementById(
                        "anomaliesList"
                    );


                if (anomaliesList) {

                    anomaliesList.innerHTML =
                        "";


                    if (
                        analysis.anomalies &&
                        analysis.anomalies.length > 0
                    ) {

                        analysis.anomalies.forEach(
                            function (anomaly) {

                                const li =
                                    document.createElement(
                                        "li"
                                    );


                                li.innerText =
                                    anomaly;


                                anomaliesList.appendChild(
                                    li
                                );
                            }
                        );

                    }

                    else {

                        const li =
                            document.createElement(
                                "li"
                            );


                        li.innerText =
                            "No suspicious indicators detected.";


                        anomaliesList.appendChild(
                            li
                        );
                    }
                }
            }


            // =================================================
            // IDENTITY VERIFICATION
            // =================================================

            if (result.verification_result) {

                const verification =
                    result.verification_result;


                // ---------------------------------------------
                // Verification Status
                // ---------------------------------------------

                const verificationStatus =
                    document.getElementById(
                        "verificationStatus"
                    );


                if (verificationStatus) {

                    verificationStatus.innerText =
                        verification.verification_status ||
                        "N/A";
                }


                // ---------------------------------------------
                // Verification Message
                // ---------------------------------------------

                const verificationMessage =
                    document.getElementById(
                        "verificationMessage"
                    );


                if (verificationMessage) {

                    verificationMessage.innerText =
                        verification.message ||
                        "";
                }


                // =================================================
                // VERIFICATION CHECKS
                // =================================================

                const verificationChecks =
                    document.getElementById(
                        "verificationChecks"
                    );


                if (verificationChecks) {

                    verificationChecks.innerHTML =
                        "";


                    const checks =
                        verification.checks ||
                        {};


                    const checked =
                        verification.checked ||
                        {};


                    const checkLabels = {

                        name_match:
                            "Name matches",

                        date_of_birth_match:
                            "Date of birth matches",

                        gender_match:
                            "Gender matches",

                        document_number_match:
                            "Document number matches",

                        document_number_format:
                            "Document number format is valid",

                        database_match:
                            "Demo database match"
                    };


                    const checkedKeys = {

                        name_match:
                            "name",

                        date_of_birth_match:
                            "date_of_birth",

                        gender_match:
                            "gender",

                        document_number_match:
                            "document_number",

                        document_number_format:
                            null,

                        database_match:
                            "database"
                    };


                    Object.keys(
                        checkLabels
                    ).forEach(
                        function (key) {

                            const li =
                                document.createElement(
                                    "li"
                                );


                            const checkedKey =
                                checkedKeys[key];


                            let isChecked =
                                true;


                            // ---------------------------------
                            // Check whether field was compared
                            // ---------------------------------

                            if (
                                checkedKey !==
                                null
                            ) {

                                isChecked =
                                    checked[
                                        checkedKey
                                    ] === true;
                            }


                            // ---------------------------------
                            // Field not available
                            // ---------------------------------

                            if (!isChecked) {

                                li.innerText =
                                    "— " +
                                    checkLabels[key] +
                                    ": Not available";
                            }


                            // ---------------------------------
                            // Field was checked
                            // ---------------------------------

                            else {

                                const passed =
                                    checks[key] === true;


                                if (passed) {

                                    li.innerText =
                                        "✓ " +
                                        checkLabels[key];
                                }

                                else {

                                    li.innerText =
                                        "⚠️ " +
                                        checkLabels[key];
                                }
                            }


                            verificationChecks.appendChild(
                                li
                            );
                        }
                    );
                }


                // =================================================
                // IDENTITY SUSPICIOUS INDICATORS
                // =================================================

                const verificationIndicators =
                    document.getElementById(
                        "verificationIndicators"
                    );


                if (verificationIndicators) {

                    verificationIndicators.innerHTML =
                        "";


                    const indicators =
                        verification.suspicious_indicators ||
                        [];


                    if (
                        indicators.length > 0
                    ) {

                        indicators.forEach(
                            function (indicator) {

                                const li =
                                    document.createElement(
                                        "li"
                                    );


                                li.innerText =
                                    indicator;


                                verificationIndicators.appendChild(
                                    li
                                );
                            }
                        );

                    }

                    else {

                        const li =
                            document.createElement(
                                "li"
                            );


                        li.innerText =
                            "No identity verification issues detected.";


                        verificationIndicators.appendChild(
                            li
                        );
                    }
                }
            }


            // =================================================
            // SUCCESS MESSAGE
            // =================================================

            status.innerText =
                result.message ||
                "Document processed successfully.";
        }


        // =================================================
        // CONNECTION / OTHER ERROR
        // =================================================

        catch (error) {

            console.error(
                "Upload error:",
                error
            );


            status.innerText =
                "Backend not connected. " +
                "Start Flask and OCR servers.";
        }


        finally {

            uploadBtn.disabled =
                false;
        }
    }
);