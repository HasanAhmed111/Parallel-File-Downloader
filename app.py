from flask import Flask
from flask import render_template
from flask import request
from flask import jsonify

from downloader import ParallelDownloader

import threading
import multiprocessing
import os

app = Flask(__name__)

downloader_instance = None
download_thread = None

download_state = {
    "status": "idle"
}


@app.route("/")
def index():

    return render_template("index.html")


@app.route("/system-info")
def system_info():

    logical_cores = multiprocessing.cpu_count()

    return jsonify({
        "logical_cores":
            logical_cores
    })


@app.route("/start", methods=["POST"])
def start_download():

    global downloader_instance
    global download_thread
    global download_state

    if download_state["status"] in [
        "downloading",
        "paused"
    ]:

        return jsonify({
            "error":
            "A download is already active."
        }), 400

    data = request.json

    url = data.get("url", "").strip()

    threads = int(data.get("threads", 1))

    if not url:

        return jsonify({
            "error":
            "URL is required"
        }), 400

    logical_cores = multiprocessing.cpu_count()

    if threads > logical_cores:

        return jsonify({
            "error":
            f"Maximum allowed threads is {logical_cores}"
        }), 400

    downloader_instance = ParallelDownloader(
            url,
            threads
        )

    download_state["status"] = "downloading"

    def run_download():

        global download_state

        success = downloader_instance.download()

        if downloader_instance.is_cancelled:

            download_state["status"] = "cancelled"

        elif success:

            download_state["status"] = "completed"

        else:

            download_state["status"] = "failed"

    download_thread = threading.Thread(
            target=run_download,
            daemon=True
        )

    download_thread.start()

    return jsonify({
        "message":
        "Download started"
    })


@app.route("/progress")
def progress():

    global downloader_instance

    if not downloader_instance:

        return jsonify({
            "progress": 0,
            "speed": 0,
            "eta": 0
        })

    return jsonify({

        "progress":
            downloader_instance.get_progress(),

        "speed":
            downloader_instance.get_speed(),

        "eta":
            downloader_instance.get_estimated_time()
    })


@app.route("/chunks")
def chunks():

    global downloader_instance

    if not downloader_instance:

        return jsonify([])

    return jsonify(
        downloader_instance.get_chunk_status()
    )


@app.route("/status")
def status():

    return jsonify(download_state)


@app.route("/pause", methods=["POST"])
def pause_download():

    global download_state

    if downloader_instance:

        downloader_instance.pause()

        download_state["status"] = "paused"

    return jsonify({
        "message":
        "paused"
    })


@app.route("/resume", methods=["POST"])
def resume_download():

    global download_state

    if downloader_instance:

        downloader_instance.resume()

        download_state["status"] = "downloading"

    return jsonify({
        "message":
        "resumed"
    })


@app.route("/cancel", methods=["POST"])
def cancel_download():

    global downloader_instance
    global download_state

    if downloader_instance:

        downloader_instance.cancel()
        downloader_instance.cleanup()

        downloader_instance = None

    download_state["is_downloading"] = False
    download_state["is_paused"] = False
    download_state["status"] = "cancelled"

    return jsonify({
        "message": "cancelled"
    })


@app.route("/open-downloads")
def open_downloads():

    path = os.path.abspath(
            "downloads"
        )

    if os.name == "nt":

        os.startfile(path)

    return jsonify({
        "message":
        "opened"
    })


if __name__ == "__main__":

    app.run(
        debug=True,
        port=5000
    )