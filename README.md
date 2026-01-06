# EVTX 檔案分析工具

這是一個使用 Flask 建立的 Web 應用程式，可以上傳 Windows 事件日誌（EVTX）檔案，解析並以時序圖展示嚴重（Critical）和警告（Warning）級別的事件。

## 功能特色

- 📤 **檔案上傳**：支援拖放或點擊上傳 EVTX 檔案
- 🔍 **結構化解析**：自動解析 EVTX 檔案並提取事件資訊
- 📊 **時序圖展示**：使用 Chart.js 繪製互動式時序圖
- 🎯 **事件過濾**：自動過濾嚴重和警告級別的事件
- 📋 **詳細列表**：顯示所有過濾後事件的詳細資訊

## 安裝步驟

1. **確保已安裝 Python 3.8 或更高版本**

2. **安裝依賴套件**：
```bash
pip install -r requirements.txt
```

## 執行應用程式

```bash
python app.py
```

應用程式將在 `http://localhost:5000` 啟動。

## 使用方式

1. 開啟瀏覽器，前往 `http://localhost:5000`
2. 點擊上傳區域或拖放 EVTX 檔案
3. 點擊「開始分析」按鈕
4. 等待解析完成後，將自動跳轉到視覺化頁面
5. 在時序圖中查看嚴重和警告事件的時間分佈
6. 點擊圖表上的點可查看事件詳情
7. 下方表格顯示所有過濾後事件的詳細資訊

## 專案結構

```
.
├── app.py              # Flask 主應用程式
├── evtx_parser.py      # EVTX 檔案解析模組
├── requirements.txt    # Python 依賴套件
├── templates/          # HTML 模板
│   ├── index.html      # 上傳頁面
│   └── visualize.html  # 視覺化結果頁面
├── uploads/            # 上傳檔案暫存目錄（自動建立）
└── README.md           # 本文件
```

## 技術棧

- **後端**：Flask 3.0.0
- **EVTX 解析**：python-evtx 0.7.4
- **前端圖表**：Chart.js 4.4.0
- **日期處理**：chartjs-adapter-date-fns

## 注意事項

- 上傳的檔案大小限制為 100MB
- 解析完成後，上傳的檔案會自動刪除
- 僅顯示嚴重（Level 1）和警告（Level 3）級別的事件
- 時序圖使用散點圖展示，X 軸為時間，Y 軸為事件級別

## 疑難排解

如果遇到 `python-evtx` 安裝問題，可能需要安裝額外的系統依賴：

**Windows**：
- 通常不需要額外依賴

**Linux**：
```bash
sudo apt-get install python3-dev
```

**macOS**：
```bash
brew install python3
```

## 授權

本專案僅供學習和個人使用。

