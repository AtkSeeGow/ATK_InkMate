# InkMate 測試 API 站台

需 Node.js 22 以上，不用 npm 安裝套件。從專案根目錄執行，保留 api、firmware/mock.mjs 和 artwork/rotation 的相對路徑。

## 本機模擬

執行 `node api/server.mjs`，開啟 [裝置監看](http://127.0.0.1:8080/)。舊版箭頭站和此站預設都用 8080，請擇一啟動。可用 INKMATE_PORT 變更連接埠。前景執行時按 Ctrl+C 停止。

1. 點「定時回報」建立模擬器。上撥與下撥切換前後圖片，短按會產生按下、短按兩個事件。
2. 選擇一張插畫，點「指定下次回報圖片」，再點定時回報驗證。指定會優先於該次輪播。
3. 點「測試收音」會上傳 1 秒合成 PCM。預期峰值 12000。瀏覽器只顯示測試結果，提示音由實機下載播放。
4. 執行 `node --test api/server.test.mjs firmware/mock.test.mjs` 驗證兩種站台。

## 時鐘展示

在 PowerShell 先執行 `$env:INKMATE_CLOCK='1'` 再啟動站台。每次 timer 依台北時間選圖。16:00 至 23:45 每 15 分鐘換一個場景，00:00 顯示天文台，00:30 至 15:30 沿用 `artwork/clock` 的半小時圖。撥桿可以預覽前後時段，下一次 timer 會回到當前時段。韌體 v0.2.1 透過 HTTP `Date` 對齊每五分鐘的刻度，請保持站台系統時間正確。將 `$env:INKMATE_CLOCK='0'` 後重啟可恢復五張輪播。

在 Windows 從專案根目錄執行 `./api/clock.ps1`，可將 `artwork/evening-src` 的分鏡輸出為 `artwork/evening` 下的 33 張直式圖和播放清單。每格的時間已畫在場景裡。

## CM5 與實機

若要讓測試站監聽所有 IPv4 介面，在 PowerShell 執行以下命令。站台不限制來源 IP。韌體的 apiBase 要填主機實際的 Wi-Fi 或有線網路 IP，不可填 0.0.0.0 或 127.0.0.1。

```powershell
$env:INKMATE_HOST='0.0.0.0'
node api/server.mjs
```

若只想開放特定網路介面，可改為下列方式。

在可信區網內將下方範例 IP 換成 CM5 自己的區網 IPv4，從專案根目錄啟動。

```sh
INKMATE_HOST=192.168.1.20 node api/server.mjs
```

Windows PowerShell 也可用 `$env:INKMATE_HOST='192.168.1.20'` 後執行 `node api/server.mjs`。裝置的 [secrets.h](../firmware/README.md) 裡 apiBase 填相同站台的網址，例如 `http://192.168.1.20:8080`，重新編譯燒錄。瀏覽器也開這個網址。收到首次回報後從右上選擇裝置 ID。模擬按鍵只改變模擬器，不會遙控實機。實機可用「指定下次回報圖片」，等下一次 /events 取得指令。

本測試站是明文 HTTP，沒有登入驗證，僅供可信區網使用。裝置狀態和最近 100 筆事件存在記憶體，重啟即清空。音訊只計算時長和峰值，不存檔、不送往外部服務。測試時請使用非敏感內容。

## 介面

- `POST /events` 和 `POST /voice` 遵循 [v0.2 格式](../firmware/README.md)。同一端點、裝置和事件編號重送時沿用原回應，保留最近 1024 組。短按及語音上傳回傳提示音編號。
- `GET /image/{id}` 讀取 48000 bytes。站台按 playlist.json 順序載入五張灰階 PNG，閾值 128，順時針轉至面板方向。首個 timer 取第一張，之後每個新 timer 前進一張，時機由韌體決定。
- `GET /audio/{id}` 取得 0.25 秒 PCM 提示音。
- `GET /status` 查詢圖片、最近 64 台裝置與事件。回應表示站台送出的指令，不保證裝置已完成顯示或播放。
- `POST /selection` 送出 application/json，例如 `{"device_id":"simulator","image":"03-rain"}`。成功回傳 204。
