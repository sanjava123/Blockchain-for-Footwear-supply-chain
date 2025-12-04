// =============================
// ELEMENT REFERENCES
// =============================
const dropArea = document.getElementById("dropArea");
const fileInput = document.getElementById("excel_file");
const uploadLabel = document.getElementById("uploadLabel");
const generateBtn = document.getElementById("generateBtn");
const loader = document.getElementById("loader");
const generateText = document.getElementById("generateText");
const uploadForm = document.getElementById("uploadForm");


// =============================
// DRAG & DROP VISUALS
// =============================
if (dropArea && fileInput) {
    const styles = getComputedStyle(document.documentElement);

    const activeBorder = () => styles.getPropertyValue("--accent").trim() || "#dc2626";
    const inactiveBorder = () => styles.getPropertyValue("--dropzone-border")?.trim() || "rgba(15,23,42,0.15)";

    const activeBg = () => styles.getPropertyValue("--dropzone-hover-bg")?.trim() || "rgba(0,0,0,0.04)";
    const inactiveBg = () => styles.getPropertyValue("--dropzone-bg")?.trim() || "rgba(255,255,255,0.02)";

    const highlight = (active) => {
        dropArea.style.borderColor = active ? activeBorder() : inactiveBorder();
        dropArea.style.background = active ? activeBg() : inactiveBg();
    };

    ["dragenter", "dragover"].forEach(event => {
        dropArea.addEventListener(event, (e) => {
            e.preventDefault();
            highlight(true);
        });
    });

    ["dragleave", "drop"].forEach(event => {
        dropArea.addEventListener(event, (e) => {
            e.preventDefault();
            highlight(false);
        });
    });

    dropArea.addEventListener("drop", (e) => {
        e.preventDefault();
        fileInput.files = e.dataTransfer.files;
        updateLabel();
    });

    fileInput.addEventListener("change", updateLabel);
}


// Update input label with selected filename
function updateLabel() {
    if (!uploadLabel || !fileInput || !fileInput.files.length) return;
    uploadLabel.textContent = fileInput.files[0].name;
}


// =============================
// AJAX UPLOAD HANDLING
// =============================
if (uploadForm) {
    uploadForm.addEventListener("submit", function (e) {
        e.preventDefault();

        if (!fileInput.files.length) {
            alert("Please select an Excel file first.");
            return;
        }

        const formData = new FormData();
        formData.append("excel_file", fileInput.files[0]);

        fetch("/manufacturer/upload", {
            method: "POST",
            body: formData
        })
        .then(res => res.json())
        .then(data => {
            if (data.error) {
                alert("Error: " + data.error);
                return;
            }

            // Successful upload
            alert("Excel uploaded successfully.");

            // Enable QR generation button
            if (generateBtn) {
                generateBtn.disabled = false;
                generateBtn.classList.add("ready");
            }

            // Optionally refresh UI
            // location.reload();
        })
        .catch(err => {
            alert("Upload failed: " + err);
        });
    });
}


// =============================
// GENERATE QR CODES
// =============================
if (generateBtn && loader && generateText) {
    generateBtn.addEventListener("click", () => {
        if (generateBtn.disabled) return;

        generateBtn.disabled = true;
        loader.classList.add("visible");
        generateText.textContent = "Generating...";

        fetch("/manufacturer/generate_qr", { method: "POST" })
            .then(res => res.json())
            .then(data => {
                loader.classList.remove("visible");
                generateText.textContent = "Generate QR Batch";

                if (data.error) {
                    alert("Error: " + data.error);
                    generateBtn.disabled = false;
                    return;
                }

                alert(`QR Generation complete. Total units: ${data.total || "unknown"}`);

                generateBtn.disabled = false;
            })
            .catch(err => {
                loader.classList.remove("visible");
                generateText.textContent = "Generate QR Batch";
                alert("Error generating QR codes: " + err);
                generateBtn.disabled = false;
            });
    });
}
