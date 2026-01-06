import json
import os
import threading
import time
import uuid
from datetime import datetime

from flask import Flask, jsonify, render_template, request, send_from_directory

from evtx_parser import filter_critical_warning_events, parse_evtx_file

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100MB max file size
app.config["SECRET_KEY"] = os.urandom(24)

# 確保上傳目錄存在
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# 進度追蹤字典
progress_store = {}


@app.route("/")
def index():
    """主頁面"""
    return render_template("index.html")


@app.route("/evtx.html")
def evtx_page():
    """EVTX 分析頁面"""
    return render_template("evtx.html")


@app.route("/upload", methods=["POST"])
def upload_file():
    """處理檔案上傳，啟動背景解析任務"""
    if "file" not in request.files:
        return jsonify({"error": "沒有選擇檔案"}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "沒有選擇檔案"}), 400

    if not file.filename.lower().endswith(".evtx"):
        return jsonify({"error": "請上傳 .evtx 檔案"}), 400

    # 儲存檔案
    file_id = str(uuid.uuid4())
    filename = f"{file_id}_{file.filename}"
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    # 初始化進度
    progress_store[file_id] = {
        "status": "parsing",
        "progress": 0,
        "total": None,
        "message": "開始解析檔案...",
        "result": None,
        "error": None,
    }

    # 啟動背景任務
    thread = threading.Thread(
        target=process_evtx_file, args=(file_id, filepath), daemon=True
    )
    thread.start()

    return jsonify({"success": True, "file_id": file_id})


@app.route("/progress/<file_id>")
def get_progress(file_id):
    """獲取解析進度"""
    if file_id not in progress_store:
        return jsonify({"error": "找不到任務"}), 404

    progress = progress_store[file_id]
    return jsonify(progress)


@app.route("/result/<file_id>")
def get_result(file_id):
    """獲取解析結果"""
    if file_id not in progress_store:
        return jsonify({"error": "找不到任務"}), 404

    progress = progress_store[file_id]

    if progress["status"] == "error":
        return jsonify({"error": progress["error"]}), 500

    if progress["status"] != "completed":
        return jsonify({"error": "任務尚未完成"}), 400

    # 返回結果
    result = progress["result"]
    return jsonify(result)


def process_evtx_file(file_id, filepath):
    """背景處理 EVTX 檔案"""
    try:
        # 進度回調函數
        def progress_callback(current, total):
            if file_id in progress_store:
                progress_store[file_id]["progress"] = current
                progress_store[file_id]["total"] = total
                if total:
                    percentage = int((current / total) * 100)
                    progress_store[file_id][
                        "message"
                    ] = f"解析中... {percentage}% ({current}/{total})"
                else:
                    progress_store[file_id][
                        "message"
                    ] = f"解析中... 已處理 {current} 條記錄"

        # 解析 EVTX 檔案（已優化，只解析需要的級別）
        events = parse_evtx_file(
            filepath, progress_callback=progress_callback, filter_immediately=True
        )

        # 由於已經在解析時過濾，events 已經是過濾後的結果
        # 但我們需要知道總共處理了多少條記錄（用於統計）
        total_processed = progress_store[file_id].get("total")
        if not total_processed:
            # 如果無法獲取總數，使用已解析的事件數作為估計
            total_processed = len(events)

        # 準備時序圖資料
        timeline_data = prepare_timeline_data(events)

        # 更新進度為完成
        progress_store[file_id].update(
            {
                "status": "completed",
                "progress": total_processed,
                "message": "解析完成！",
                "result": {
                    "file_id": file_id,
                    "total_events": total_processed,  # 總處理的記錄數
                    "filtered_events": len(
                        events
                    ),  # 過濾後的事件數（Critical + Warning）
                    "timeline_data": timeline_data,
                },
            }
        )

    except ImportError as e:
        progress_store[file_id].update(
            {
                "status": "error",
                "error": f"缺少必要的模組: {str(e)}。請執行 pip install -r requirements.txt",
            }
        )
    except Exception as e:
        import traceback

        error_detail = traceback.format_exc()
        print(f"解析錯誤: {error_detail}")
        progress_store[file_id].update(
            {"status": "error", "error": f"解析檔案時發生錯誤: {str(e)}"}
        )
    finally:
        # 清理上傳的檔案
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except:
                pass


@app.route("/visualize")
def visualize():
    """顯示時序圖頁面"""
    return render_template("visualize.html")


def prepare_timeline_data(events):
    """準備時序圖所需的資料格式"""
    timeline_data = {"critical": [], "warning": []}

    for event in events:
        timestamp = event.get("timestamp", "")
        level = event.get("level", "").lower()
        event_id = event.get("event_id", "")
        source = event.get("source", "")
        message = event.get("message", "")[:100]  # 限制訊息長度

        data_point = {
            "timestamp": timestamp,
            "event_id": event_id,
            "source": source,
            "message": message,
            "full_data": event,
        }

        if "critical" in level or level == "1":
            timeline_data["critical"].append(data_point)
        elif "warning" in level or level == "2":
            timeline_data["warning"].append(data_point)

    # 按時間戳排序
    timeline_data["critical"].sort(key=lambda x: x["timestamp"])
    timeline_data["warning"].sort(key=lambda x: x["timestamp"])

    return timeline_data


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
