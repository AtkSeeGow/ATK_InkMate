# InkMate 桌上相框 v0.1

![組裝示意](preview.png)

此版供試印與比對尺寸，背面開放，尚無固定板子的卡扣。預覽中的時鐘是示意畫面，未模擬 PCB、接頭與線材。

- 前框 112 × 74 × 14 mm，開窗 88 × 53.4 mm，內槽 101.5 × 61.2 mm。左右兩側各留 48 mm 高的開口。
- 底座 84 × 45 × 10 mm，插槽寬 14.6 mm，設計後傾 12°。實際角度會受間隙影響。
- 依據 [RobotShop 轉列的原廠尺寸](https://www.robotshop.com/products/waveshare-esp32-s3-397-e-paper-development-board-800480-ai-voice-wi-fi-bluetooth-5-no-battery)，板身 99.5 × 60 mm，顯示區 86.4 × 51.84 mm。暫定兩者同心，尚未核對實板。

## 試印與組裝

1. STL 以 mm 匯入，使用 100% 比例。建議 PLA、0.2 mm 層高、3 道外牆及 15% 填充。兩件已按免支撐方向匯出。前框正面貼床，底座以短端貼床直立列印，建議底座加 5 mm brim。
2. 先印前框，正面朝下平放，從背面輕放板子。核對四邊、排線、USB 插頭與按鍵位置。若有干涉請停止，避免擠壓面板。
3. 確認顯示區對齊後，試裝時可用可移除絕緣膠帶跨接 PCB 空白邊緣與框體，避開元件、排線及玻璃。確認牢固後才立起。底座較長的平面朝後，將框下緣放入插槽。

修改 model.py 的 OFFSET 可調整開窗中心，單位 mm，向右及向上為正。以 Python 3 執行 model.py 重建 STL。preview.py 另需 NumPy、Pillow 和 Windows Arial 字型。
