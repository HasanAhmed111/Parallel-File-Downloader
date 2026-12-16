let interval = null;
let maxThreads = 1;

let previousStatus = "idle";

function showToast(type, title, message) {

    const container =
        document.getElementById(
            "toastContainer"
        );

    const toast =
        document.createElement("div");

    toast.className =
        `toast ${type}`;

    toast.innerHTML = `

        <div class="toast-title">
            ${title}
        </div>

        <div class="toast-message">
            ${message}
        </div>
    `;

    container.appendChild(toast);

    setTimeout(() => {

        toast.classList.add("hide");

        setTimeout(() => {
            toast.remove();
        }, 300);

    }, 3500);
}


window.onload = async () => {

    await loadSystemInfo();

    updateButtons({
        status: "idle"
    });

    startPolling();

    setupTheme();
};

async function loadSystemInfo() {

    const response =
        await fetch("/system-info");

    const data =
        await response.json();

    maxThreads =
        data.logical_cores;

    const slider =
        document.getElementById("threadSlider");

    const threadInput =
        document.getElementById("threadInput");

    slider.max = maxThreads;
    slider.value = 1;

    threadInput.max = maxThreads;
    threadInput.value = 1;

    document.getElementById(
        "threadCount"
    ).innerText = 1;

    document.getElementById(
        "systemInfo"
    ).innerHTML = `
        <p>
            Logical CPU Threads:
            ${data.logical_cores}
        </p>

        <p>
            Maximum Allowed Threads:
            ${data.logical_cores}
        </p>
    `;

    slider.oninput = () => {

        threadInput.value = slider.value;

        document.getElementById(
            "threadCount"
        ).innerText = slider.value;
    };

    threadInput.oninput = () => {

        let value =
            parseInt(threadInput.value);

        if (isNaN(value) || value < 1) {
            value = 1;
        }

        if (value > maxThreads) {

        showToast(
            "warning",
            "Thread Limit Reached",
            `Maximum allowed threads is ${maxThreads}`
        );

            value = maxThreads;
        }

        threadInput.value = value;
        slider.value = value;

        document.getElementById(
            "threadCount"
        ).innerText = value;
    };
}

function startPolling() {

    if (interval) {
        clearInterval(interval);
    }

    interval = setInterval(
        updateProgress,
        500
    );
}


async function startDownload() {

    const url =
        document.getElementById("url").value;

    const threads =
        parseInt(
            document.getElementById(
                "threadSlider"
            ).value
        );

    if (!url.trim()) {

    showToast(
        "warning",
        "Missing URL",
        "Please enter a valid download URL."
    );

        return;
    }

    startPolling();

    const response =
        await fetch("/start", {

            method: "POST",

            headers: {
                "Content-Type":
                    "application/json"
            },

            body: JSON.stringify({
                url,
                threads
            })
        });

    const result =
        await response.json();

    if (!response.ok) {

    showToast(
        "error",
        "Download Failed",
        result.error
    );

        return;
    }

    document.getElementById(
        "threadContainer"
    ).innerHTML = "";

    document.getElementById(
        "mainProgress"
    ).value = 0;

    document.getElementById(
        "progressText"
    ).innerText = "0%";

    document.getElementById(
        "speed"
    ).innerText = "0 MB/s";

    document.getElementById(
        "eta"
    ).innerText = "N/A";

    document.getElementById(
        "status"
    ).innerText = "Downloading";

    showToast(
        "success",
        "Download Started",
        `Using ${threads} download thread(s).`
    );
}

async function updateProgress() {

    const progressResponse =
        await fetch("/progress");

    const progressData =
        await progressResponse.json();

    document.getElementById(
        "mainProgress"
    ).value = progressData.progress;

    document.getElementById(
        "progressText"
    ).innerText =
        progressData.progress.toFixed(1) + "%";

    document.getElementById(
        "speed"
    ).innerText =
        progressData.speed.toFixed(2) + " MB/s";

    if (progressData.eta > 0) {

        document.getElementById(
            "eta"
        ).innerText =
            progressData.eta.toFixed(1) + " s";
    }

    const statusResponse =
        await fetch("/status");

    const statusData =
        await statusResponse.json();

    document.getElementById(
        "status"
    ).innerText =
        statusData.status;

    if (
        statusData.status !== previousStatus
    ) {

        if (
            statusData.status === "completed"
        ) {

            showToast(
                "success",
                "Download Completed",
                "File downloaded successfully."
            );
        }

        else if (
            statusData.status === "failed"
        ) {

            showToast(
                "error",
                "Download Failed",
                "An error occurred during download."
            );
        }

        previousStatus =
            statusData.status;
    }

    updateButtons(statusData);

    const chunksResponse =
        await fetch("/chunks");

    const chunks =
        await chunksResponse.json();

    renderThreadCards(chunks);
}

function renderThreadCards(chunks) {

    const container =
        document.getElementById(
            "threadContainer"
        );

    container.innerHTML = "";

    chunks.forEach(chunk => {

        container.innerHTML += `
            <div class="thread-card ${chunk.status}">

                <div class="thread-card-header">

                    <h3>
                        Thread ${chunk.id + 1}
                    </h3>

                    <span>
                        ${chunk.status}
                    </span>

                </div>

                <progress
                    value="${chunk.progress}"
                    max="100">
                </progress>

                <p>
                    Progress:
                    ${chunk.progress.toFixed(1)}%
                </p>

                <p>
                    Speed:
                    ${chunk.speed.toFixed(2)} MB/s
                </p>

            </div>
        `;
    });
}

async function pauseDownload() {

    await fetch("/pause", {
        method: "POST"
    });

    showToast(
        "info",
        "Download Paused",
        "The download has been paused."
    );
}

async function resumeDownload() {

    await fetch("/resume", {
        method: "POST"
    });

    showToast(
        "success",
        "Download Resumed",
        "The download has resumed."
    );
}

async function cancelDownload() {

    await fetch("/cancel", {
        method: "POST"
    });

    document.getElementById(
        "mainProgress"
    ).value = 0;

    document.getElementById(
        "progressText"
    ).innerText = "0%";

    document.getElementById(
        "speed"
    ).innerText = "0 MB/s";

    document.getElementById(
        "eta"
    ).innerText = "N/A";

    document.getElementById(
        "status"
    ).innerText =
        "Cancelled";

    document.getElementById(
        "threadContainer"
    ).innerHTML = "";

    showToast(
        "error",
        "Download Cancelled",
        "The current download was cancelled."
    );

}


async function openDownloads() {

    await fetch("/open-downloads");
}

function updateButtons(state) {

    const startBtn =
        document.getElementById(
            "startBtn"
        );

    const pauseBtn =
        document.getElementById(
            "pauseBtn"
        );

    const resumeBtn =
        document.getElementById(
            "resumeBtn"
        );

    const cancelBtn =
        document.getElementById(
            "cancelBtn"
        );

    if (
        state.status === "idle" ||
        state.status === "completed" ||
        state.status === "failed" ||
        state.status === "cancelled"
    ) {

        startBtn.disabled = false;

        pauseBtn.disabled = true;
        resumeBtn.disabled = true;
        cancelBtn.disabled = true;
    }

    else if (
        state.status === "downloading"
    ) {

        startBtn.disabled = true;

        pauseBtn.disabled = false;
        resumeBtn.disabled = true;
        cancelBtn.disabled = false;
    }

    else if (
        state.status === "paused"
    ) {

        startBtn.disabled = true;

        pauseBtn.disabled = true;
        resumeBtn.disabled = false;
        cancelBtn.disabled = false;
    }
}

function setupTheme() {

    const toggle =
        document.getElementById(
            "themeToggle"
        );

    toggle.addEventListener(
        "change",
        () => {

            document.body.classList.toggle(
                "light-mode"
            );
        }
    );
}

