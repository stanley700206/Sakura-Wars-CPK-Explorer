# Sakura Wars CPK Explorer v0.1.0
唯讀實驗版。選擇 CUSA13384 或 disk 資料夾，掃描所有 CPK，匯出分析報告 ZIP。
GitHub：建立獨立私人 repo，上傳本資料夾全部檔案（包含 .github/workflows/build.yml），Actions > Build Windows EXE > Run workflow。成功後在該次執行頁面 Artifacts 下載 ZIP，解壓後雙擊 EXE，不需 Python。
搜尋以空格分隔，任一關鍵字符合即顯示。畫面最多顯示一萬筆，報告包含全部目錄、UI 候選、重複路徑與錯誤。重複路徑不代表已確認遊戲實際覆蓋順序。
支援標準具名 TOC、明文及 CRI XOR @UTF，64 位元偏移。ITOC-only、特殊封包及 CRILAYLA 解壓縮尚未支援。取出資源只複製封包 payload，不覆寫現有檔案。尚未提供貼圖預覽或 MOD 製作。未在真實遊戲封包或 Windows GUI 實測。
