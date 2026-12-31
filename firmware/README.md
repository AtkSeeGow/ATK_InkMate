# InkMate 裝置端 v0.2.1

若要以五張漫畫插畫和網頁監看測試，請使用 [InkMate 測試 API 站台](../api/README.md) 取代下方第 3 步的箭頭站。兩者使用相同的裝置端協定。

目標板為 Waveshare ESP32-S3-ePaper-3.97（ESP32-S3 N16R8）。本版用測試站驗證裝置流程。預設 Wi-Fi 空白，編譯成功後仍需填入設定、重新編譯及燒錄才能連線。

## 本機設定

以下命令從專案根目錄執行。需要 Git、Node.js 22 以上與 Arduino CLI。使用 Arduino IDE 時也可按下列設定選板。

1. 執行 `node firmware/prepare.mjs`，從指定版本的 [Waveshare 範例](https://github.com/waveshareteam/ESP32-S3-ePaper-3.97/tree/b7275c245e490c8534782af95d8943ebc240c7c2/examples/arduino/examples) 準備電子紙與 ES8311 驅動。
2. 複製 `firmware/InkMate/example.h` 為同目錄的 `secrets.h`，填入最多三組 2.4 GHz Wi-Fi，未用的留空。將 `apiBase` 設為測試電腦或 CM5 的區網網址，結尾不加斜線。密碼會編入韌體，請勿分享含設定的編譯產物。
3. 執行 `node --test firmware/mock.test.mjs` 測試 API。執行 `node firmware/mock.mjs` 啟動測試站，監聽所有介面的 TCP 8080。測試站僅供可信區網，使用明文 HTTP 且沒有驗證。測完按 Ctrl+C 停止。
4. ESP32 Arduino 核心使用 3.3.7。選 ESP32S3 Dev Module、16 MB Flash、OPI PSRAM、USB CDC On Boot Enabled、16M Flash (3MB APP/9.9MB FATFS)。以下為已有 Arduino CLI 的 PowerShell 建置方式。

```powershell
$index = 'https://espressif.github.io/arduino-esp32/package_esp32_index.json'
arduino-cli core update-index --additional-urls $index
arduino-cli core install esp32:esp32@3.3.7 --additional-urls $index
$board = 'esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,CDCOnBoot=cdc,PartitionScheme=app3M_fat9M_16MB'
arduino-cli compile --fqbn $board --output-dir .build/bin firmware/InkMate
```

## 實機驗收

確認連接埠及板上原有資料可覆寫後才燒錄。序列埠速率為 115200。

- 開機時依序檢查裝置啟動、連接 Wi-Fi、連接伺服器、準備完成四個階段。電子紙刷新期間會合併更新，快速連線可能直接跳到插畫。關閉基地台或測試站再開機，確認分別出現無法連線或伺服器無回應提示，恢復後應自動重試。已有插畫時斷線會保留插畫。
- 長按中鍵開始收音，確認時雨羽衣側耳聆聽，對話框顯示「嗯，我在聽。」、放開提示和 15 秒上限。收音中切換插畫，放開後應顯示最新下載的圖片。未收到新圖時應恢復原畫面。畫面可能落後實際收音，極短的錄音可能略過提示，起訖以序列埠為準。
- 開機連線後立即送出 timer。韌體依成功回應的 HTTP `Date` 標頭排定下一個五分鐘刻度，涵蓋每小時的 00、15、30、45 分。若在 16:14:14 收到回應，序列埠應顯示 `Next timer in 46000 ms`，下次約 16:15 回報。按鍵與收音不會重設計時。若時間標頭缺漏或時分秒無效，改為五分鐘後再試。網路傳輸與電子紙刷新仍需時間。
- 第一組 Wi-Fi 不可用時檢查第二組能否接手。每組最多等十秒。
- 測試站預設顯示向上箭頭。下撥顯示向下箭頭，上撥切回。重複上撥仍應收到獨立請求，同圖不重刷。
- 按下立即送出 `lever_press`。600 ms 內放開會再送 `lever_short`，測試站回傳約 0.25 秒提示音。電子紙刷新時也要能收到操作。
- 長按滿 600 ms 後，序列埠顯示 `Recording` 才開始說話。放開或錄滿 15 秒會停止並上傳，繼續按住不重錄。錄音會中斷正在播放的聲音。請測試連續兩段錄音、長按超時及上傳期間操作撥桿。
- 測試站收到錄音後顯示時長與峰值，再回傳短提示音。比較安靜和說話時的峰值，若始終為 0，請檢查 I2S 收音通道。若頻繁接近 32768，請檢查是否需調低增益。提示音只代表站台已接收，無法驗證語音清晰度。
- [原廠按鍵定義](https://github.com/waveshareteam/ESP32-S3-ePaper-3.97/blob/b7275c245e490c8534782af95d8943ebc240c7c2/examples/esp-idf/08_ESP32-S3_e-Paper-3.97/components/button_bsp/button_bsp.c)為 GPIO 4 上撥、5 按下、6 下撥，低電位有效。裝殼後需確認方向。

## 內建畫面

韌體內附時雨羽衣全身直式插畫與繁體中文對話框，離線也可顯示。原圖為 [角色分鏡](../artwork/status.png)，由左至右、由上至下依序為醒來、尋找 Wi-Fi、呼叫伺服器、揮手、斷線、等待回應、側耳收音，最後一格保留。若要改版，在裝有微軟正黑體的 Windows 上從專案根目錄執行 `./firmware/screens.ps1`，可重新產生 `firmware/InkMate/screens.h` 和 `.build` 下的單色 PNG 預覽。一般編譯不需執行這一步。

## 暫定 API

`POST /events` 傳 JSON，例如

```json
{"device_id":"112233445566","event":"lever_up","event_id":"815bf962-1","firmware_version":"0.2.1","wifi_rssi":-56}
```

事件為 timer、lever_up、lever_down、lever_press、lever_short。站台應將短按功能綁在 lever_short，避免長按誤觸。

錄音另送 `POST /voice`，標頭帶 `X-Device-Id`、`X-Event-Id`、`Content-Type: application/octet-stream` 及 Content-Length。內容為 24 kHz 單聲道、有號 16-bit little-endian PCM，無 WAV 檔頭，上限 720000 bytes。裝置在 PSRAM 暫存，最多兩段排隊等待上傳，佇列滿或三次嘗試都失敗時捨棄。測試站不存音檔、不做辨識。僅在可信區網用非敏感語句測試，HTTP 沒有加密。

兩個端點都以裝置與事件編號辨識重試。HTTP 204 代表維持現狀。HTTP 200 可帶下列任一或兩個標頭，值限 1 至 48 個英數字、底線或連字號。下載要提供 Content-Length。

| 標頭 | GET 路徑 | 內容 |
| --- | --- | --- |
| X-InkMate-Image | /image/{圖片編號} | 800 × 480，逐列 MSB 優先，1 白 0 黑，無檔頭，48000 bytes |
| X-InkMate-Audio | /audio/{播放指令編號} | 24 kHz 單聲道有號 16-bit little-endian PCM，無檔頭，最長 30 秒 |

韌體以 25 ms 防彈跳，事件依序送出，前一筆網路請求仍在進行時會排隊。操作佇列最多 32 筆，媒體佇列 8 筆，滿時捨棄新項並記錄。每筆 POST 最多嘗試三次，失敗後放棄該筆並輪換網路。佇列及最近顯示和播放的編號只存於記憶體。範例箭頭與提示音僅供驗收，實際互動和內容生成方式尚未定案。
