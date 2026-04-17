// ─── Config ───────────────────────────────────────────────────────────────────
const API_BASE_URL = "https://fastapi-server-production-e144.up.railway.app";
const POLL_INTERVAL_MS = 2000;

// ─── State ────────────────────────────────────────────────────────────────────
let targetFile = null;
let referenceFile = null;
let pollTimer = null;

// ─── DOM Refs ─────────────────────────────────────────────────────────────────
const masterForm       = document.getElementById("masterForm");
const submitBtn        = document.getElementById("submitBtn");
const submitLabel      = document.getElementById("submitLabel");

const targetZone       = document.getElementById("targetZone");
const targetInput      = document.getElementById("targetInput");
const targetFileName   = document.getElementById("targetFileName");

const referenceZone    = document.getElementById("referenceZone");
const referenceInput   = document.getElementById("referenceInput");
const referenceFileName = document.getElementById("referenceFileName");

const statusSection    = document.getElementById("statusSection");
const jobIdDisplay     = document.getElementById("jobIdDisplay");
const stepQueued       = document.getElementById("stepQueued");
const stepProcessing   = document.getElementById("stepProcessing");
const stepDone         = document.getElementById("stepDone");
const spinner          = document.getElementById("spinner");
const errorMessage     = document.getElementById("errorMessage");
const downloadBtn      = document.getElementById("downloadBtn");

// ─── Upload Zone Setup ────────────────────────────────────────────────────────
function setupUploadZone(zone, input, labelEl, onFile) {
  // Click to open file picker
  zone.addEventListener("click", () => input.click());

  // File picker change
  input.addEventListener("change", () => {
    if (input.files[0]) onFile(input.files[0]);
  });

  // Drag & drop
  zone.addEventListener("dragover", (e) => {
    e.preventDefault();
    zone.classList.add("dragover");
  });

  zone.addEventListener("dragleave", () => {
    zone.classList.remove("dragover");
  });

  zone.addEventListener("drop", (e) => {
    e.preventDefault();
    zone.classList.remove("dragover");
    const file = e.dataTransfer.files[0];
    if (file) onFile(file);
  });
}

setupUploadZone(targetZone, targetInput, targetFileName, (file) => {
  targetFile = file;
  targetFileName.textContent = `✓ ${file.name}`;
  targetZone.classList.add("has-file");
});

setupUploadZone(referenceZone, referenceInput, referenceFileName, (file) => {
  referenceFile = file;
  referenceFileName.textContent = `✓ ${file.name}`;
  referenceZone.classList.add("has-file");
});

// ─── Form Submit ──────────────────────────────────────────────────────────────
masterForm.addEventListener("submit", async (e) => {
  e.preventDefault();

  if (!targetFile) {
    alert("Please select a target track.");
    return;
  }

  // Reset UI
  resetStatus();
  setSubmitting(true);
  statusSection.classList.remove("hidden");
  spinner.classList.remove("hidden");

  const formData = new FormData();
  formData.append("target", targetFile);
  if (referenceFile) {
    formData.append("reference", referenceFile);
  }

  try {
    const res = await fetch(`${API_BASE_URL}/upload`, {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Upload failed" }));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }

    const { job_id } = await res.json();
    jobIdDisplay.textContent = job_id;

    startPolling(job_id);
  } catch (err) {
    showError(err.message);
    setSubmitting(false);
    spinner.classList.add("hidden");
  }
});

// ─── Polling ──────────────────────────────────────────────────────────────────
function startPolling(jobId) {
  pollTimer = setInterval(() => pollStatus(jobId), POLL_INTERVAL_MS);
  pollStatus(jobId); // immediate first check
}

async function pollStatus(jobId) {
  try {
    const res = await fetch(`${API_BASE_URL}/status/${jobId}`);
    if (!res.ok) throw new Error(`Status check failed: HTTP ${res.status}`);

    const job = await res.json();
    updateSteps(job.status);

    if (job.status === "done") {
      clearInterval(pollTimer);
      spinner.classList.add("hidden");
      setSubmitting(false);
      downloadBtn.onclick = async (e) => {
        e.preventDefault();
        const originalText = downloadBtn.innerHTML;
        downloadBtn.innerHTML = "⏳ Preparing download…";
        try {
          const res = await fetch(`${API_BASE_URL}/download/${jobId}`);
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          const blob = await res.blob();
          // Use a blob: URL (same-origin) so the `download` attribute works
          // across all browsers including Opera mobile — cross-origin hrefs
          // ignore the download attribute and just navigate instead.
          const blobUrl = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = blobUrl;
          a.download = "mastered.wav";
          document.body.appendChild(a);
          a.click();
          document.body.removeChild(a);
          setTimeout(() => URL.revokeObjectURL(blobUrl), 5000);
        } catch (err) {
          alert("Download failed: " + err.message);
        } finally {
          downloadBtn.innerHTML = originalText;
        }
      };
      downloadBtn.classList.remove("hidden");
    } else if (job.status === "error") {
      clearInterval(pollTimer);
      spinner.classList.add("hidden");
      setSubmitting(false);
      showError(job.error || "An unknown error occurred during processing.");
    }
  } catch (err) {
    clearInterval(pollTimer);
    spinner.classList.add("hidden");
    setSubmitting(false);
    showError(err.message);
  }
}

// ─── Step UI ──────────────────────────────────────────────────────────────────
function updateSteps(status) {
  const connectors = document.querySelectorAll(".step-connector");

  // Reset all
  [stepQueued, stepProcessing, stepDone].forEach((s) => {
    s.classList.remove("active", "complete");
  });
  connectors.forEach((c) => c.classList.remove("complete"));

  if (status === "queued") {
    stepQueued.classList.add("active");
  } else if (status === "processing") {
    stepQueued.classList.add("complete");
    connectors[0]?.classList.add("complete");
    stepProcessing.classList.add("active");
  } else if (status === "done") {
    stepQueued.classList.add("complete");
    stepProcessing.classList.add("complete");
    stepDone.classList.add("complete");
    connectors.forEach((c) => c.classList.add("complete"));
  } else if (status === "error") {
    // leave steps dim, error message will show
  }
}

// ─── Helpers ──────────────────────────────────────────────────────────────────
function setSubmitting(isSubmitting) {
  submitBtn.disabled = isSubmitting;
  submitLabel.textContent = isSubmitting ? "Processing…" : "Master My Track";
}

function showError(msg) {
  errorMessage.textContent = `❌ Error: ${msg}`;
  errorMessage.classList.remove("hidden");
}

function resetStatus() {
  errorMessage.classList.add("hidden");
  errorMessage.textContent = "";
  downloadBtn.classList.add("hidden");
  downloadBtn.href = "#";
  spinner.classList.add("hidden");
  jobIdDisplay.textContent = "";
  [stepQueued, stepProcessing, stepDone].forEach((s) => {
    s.classList.remove("active", "complete");
  });
  document.querySelectorAll(".step-connector").forEach((c) => {
    c.classList.remove("complete");
  });
}
