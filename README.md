# Sakura Wars CPK Explorer v0.1.4
Windows 11 唯讀工具。保留 v0.1.0 CPK 掃描、搜尋、報告及取出功能。新增 PACx402L split LZ4 解壓、DDS DXT1/3/5 掃描、預覽、縮放、DDS/PNG/全部 PNG ZIP 匯出。可直接開啟 PAC 或雙擊 CPK 清單中的 PAC。原始檔不修改。貼圖以區塊及解壓偏移識別，尚非完整具名 PAC 目錄解析。其他 PAC 版本、CRILAYLA、GNF 解碼及重新封包尚未支援。單一 PAC/解壓區塊上限 256 MiB。

將本包檔案上傳既有 GitHub repository，更新 .github/workflows/build.yml，Actions > Build Windows EXE > Run workflow > main，完成後從 Artifacts 下載 EXE。使用者無須安裝 Python。測試使用五個真實 PAC 樣本，成功解出 11 張 DDS；樣本未包含於本包。Windows GUI 及 Actions 尚待實測。

## v0.1.2
- 批次貼圖總覽：依目前搜尋結果掃描 PAC，可取消；更新優先依已知 arukas 優先序。
- 點縮圖開啟該 PAC，匯出完整 PNG ZIP 與 manifest.csv。大量資源可能耗時及占用記憶體，建議先搜尋 ui/。
- PNG 替換／實驗封包：同尺寸 DXT1/DXT5，重建 mipmap，保留 DDS 標頭；只支援 split 貼圖。輸出新 PAC 並重新解包逐位元組驗證，禁止覆寫既有檔案。未驗證遊戲載入，不提供 CPK 重封包。
- 子視窗圖示、深色清單、透明棋盤格。
- GitHub Actions 手動執行 Build Windows EXE。不要上傳遊戲 PAC/CPK。

## v0.1.4
新增 DX10 BC7 (DXGI 98/99) 貼圖預覽與匯出、相同標頭及長度的 DDS 匯入、替換前後比較。PNG 編碼仍限 DXT1/DXT5；BC7 PNG 編碼尚未支援。每次另存一張替換貼圖，可重新開啟輸出 PAC 繼續修改。保留原始 CPK，不覆寫既有輸出。內部名稱仍以區塊與偏移識別；完整具名目錄及未知 chunk 格式尚未解析。實際遊戲載入與 Windows GUI 尚未驗證。
真實樣本：7 個 PAC 共 58 張貼圖（含 19 張新增 BC7），每個 PAC 第一張貼圖重新封裝並解包比對成功；BC7 樣本使用原始 DDS 做 round-trip，未驗證修改後 BC7 的遊戲顯示。樣本不包含於原始碼 ZIP。

## v0.1.4 PAC / 字型分析
新增主畫面兩個分析按鈕，可直接開啟原始 PAC 或分析 CPK 選取項目。資源標記頁是簽章掃描，並非完整 PAC 索引。BINA 可按已驗證的長度匯出；字型頁解析 KFCS 內嵌 SFNT cmap 並預覽輪廓，支援私用區篩選、每頁 60 字。TNFB 僅解析已觀察到的排序字碼表，未驗證貼圖 UV 對照。報告 ZIP 不含原始字型。原始檔不修改。Windows GUI 及遊戲載入尚待實測。

## v0.1.5 深度資源搜尋
先掃描所有 CPK，再按「PAC 深度資源搜尋」。預設 UI / 字型範圍，可改全部 PAC 或目前搜尋結果。更新優先沿用既有優先規則。開始後可取消，完成後匯出 Sakura_Deep_Search_Report.zip。報告包含關鍵字命中、疑似引用、全部候選、已掃描清單與錯誤。內部字串為解壓區段中的 ASCII 零結尾名稱，Offset 為區段內位置；引用為命名規則推測，非完整 BINA 指標解析。略過 CPK 外層壓縮及超過 256 MiB 的 PAC；每 PAC 最多 5000 候選，畫面最多 10000，報告包含其餘候選。DDS 資料區以標頭推算排除。原始 CPK 不修改。

## v0.1.7 Xbox 按鍵實驗
從 Microsoft 官方 https://github.com/microsoft/DirectXTex/releases 下載 Windows x64 texconv.exe，放在 Explorer EXE 同一資料夾，或在程式提示時選擇。工具不隨 ZIP 散布。開啟原始 ui_bt_sol_01_zh.pac，選 split000:4211856 256x128 BC7，按 Xbox 按鍵實驗，確認比較預覽後另存。也可使用 PNG／DDS 替換匯入自製 PNG。另存 PAC 及 .original.bak，原始 CPK 不變；備份可手動還原。尚未支援遊戲載入或 CPK 重建。texconv Windows 實機編碼待驗證。

## v0.1.7
- Xbox 字母統一使用粗體字型（Windows Arial Bold 優先），依字形邊界置中。
- 新增 verify.py，獨立驗證 DDS 標頭、區段長度、非目標資源及 root 非壓縮索引資料。
- 輸出 PAC、原始 .bak 與 .verify.txt（SHA256）；不覆寫既有檔案，失敗清理本次建立檔案。
- 尚未支援 CPK 寫回或遊戲覆蓋載入；原始 CPK 維持唯讀。

## v0.1.8 CPK 實驗替換
掃描 CPK → CPK 實驗替換 → 定位資源 → 選擇原始及修改 PAC → 選擇封包 → 替換前檢查 → 建立實驗 CPK。輸出至遊戲以外的資料夾，需足夠空間容納整個 CPK。原始 CPK 保留不動；本版不自動安裝或還原。只支援可修改的 named TOC、無外層壓縮、較小或等長 PAC；遇到額外索引或 CRC 拒絕操作。實際遊戲 CPK 尚未測試。請更新 build.yml 與全部 Python 檔案。

## v0.1.9 唯讀 CPK 深度結構分析

主畫面按「CPK 深度結構分析」選擇 arukas_0.cpk，或在實驗替換視窗定位並選取資源後按同名按鈕，自動帶入封包及目標路徑。按「開始深度分析」，完成後按「匯出結構分析 ZIP」。報告包含 Header 欄位、阻擋條件、各索引的封包標記、大小、欄位、首筆資料、筆數及目標 TOC 資料。無法解析的索引會記錄錯誤；不會解除原有安全限制，也不會匯出遊戲資源內容。CRC 演算法及巢狀索引尚未驗證。

## v0.2.1 — GTOC 實驗相容
保留舊版功能。Gdata/Fdata/AttrData 解析與匯出完整列；僅允許已列入實驗白名單的連結欄位，未知欄位、CRC 或其他索引仍停止。白名單不是正式格式規格。原始 CPK 不修改，輸出獨立副本，驗證非修改區域逐位元組一致。Header 容量欄位沿用前版 delta 更新策略，真實語義尚未驗證。先執行替換前檢查，若失敗匯出新版深度報告。若通過，輸出到遊戲外，至少 15 GB 可用空間。尚未驗證真實 CPK 或 Windows 遊戲載入。

## v0.2.1
- 支援報告中的 SortFlink 排列、單群組及零容量 AttrData，驗證連結及 TOC ID，不改寫 GTOC。
- Header 容量僅在等於 TOC 合計或有 GTOC 且等於兩倍合計時更新對應差值；其他情況停止並要求新報告。兩倍規則屬實驗假設，未經遊戲驗證。
- 深度分析新增 TOC 大小合計。原始 CPK 不修改。

## v0.2.2 按鍵資源追蹤
先掃描實際啟動遊戲的資料夾，再開啟「按鍵資源追蹤」。預設目標 ui_bt_sol_01_zh.pac，預期 Xbox PAC 可選填。開始追蹤分析後匯出 Sakura_Button_Trace_Report.zip。分析所有掃描到的同路徑重複資源，不使用舊版批次更新優先過濾；報告包含靜態 Lua 設定、SHA256、目標 PNG、UI/字型候選 DDS 索引及私用區碼位。Lua 不執行；優先順序不代表執行時實際載入。未辨識的格式及掃描錯誤會記錄。獨立 CPK 回讀可選桌面實驗 CPK，確認與預期 PAC 的雜湊並預覽。貼圖視窗新增醒目 TEST 貼圖（BC7 需 texconv，DXT1/5 使用 Pillow），另存 PAC，不直接修改遊戲。先匯出報告再決定是否測試。候選清單不是自動辨識按鍵圖案，字型私用碼也不代表按鍵。掃描可能耗時，支援停止並匯出部分結果。

## v0.2.3 全域 DDS 貼圖瀏覽器
掃描所有 CPK 後，點選「全域貼圖瀏覽器」→「產生縮圖」。不套用更新優先過濾，沿用 v0.2.2 候選範圍，字型與共用 UI 優先。每頁 12 張，支援 PAC/CPK 搜尋、最大邊長篩選、黑白/棋盤背景、標記及原尺寸捲動與 50–400% 放大。縮圖快取僅在視窗工作階段有效；重新產生會清除標記。匯出縮圖 ZIP 包含全部已產生的 PNG（最大邊 768）、manifest.csv 與錯誤/取消狀態；不受目前篩選影響。原尺寸可點縮圖回讀。非 DDS 或解析失敗的資源不會顯示；不代表執行時實際使用。原始 CPK 不修改。Windows GUI 尚待實機測試。

## v0.2.4
掃描後開啟「已知按鍵／字型／多資源」。清單根據亞洲版縮圖報告的 11 個 DDS 位置建立。先匯出完整字型 ZIP（原尺寸 PNG、512 像素分區、像素座標 CSV、可解析的字元清單；尚無字元至 UV 映射）。選取 patch 封包的 ui_option_zh.pac，開啟 PAC 編輯器，選 split000:874912，使用醒目 TEST 貼圖或匯入同尺寸 PNG。將另存的修改 PAC 加入佇列，再建立多資源 CPK。每次限同一來源 CPK，不同封包分開處理。同一 PAC 的多張貼圖須依序編輯後只加入最後版本。沿用 DXT1/DXT5 編碼及 BC7 texconv；不支援變大 PAC。所有輸出須為新檔案。遊戲載入未驗證。

## v0.2.5
新增區域 Xbox 編輯：拖曳框選、A/B/X/Y/LB/RB/LT/RT、區域 PNG、透明遮罩、復原、編碼後比較及另存 PAC。已知資源視窗直接選中指定 DDS。
建議先選 arukas_patch.cpk 的 ui/ui_option_zh.pac（split000:874912），按醒目 TEST 貼圖，另存新 PAC，再於已知資源視窗加入修改 PAC、建立多資源 CPK。不要覆寫原始 CPK。若安全檢查拒絕，保留錯誤訊息。
區域外像素在編碼前不變；有損 DDS 重新編碼可能影響其他像素。BC7 需要 texconv。Windows GUI 及實際遊戲載入尚未驗證。

## v0.2.6
- 設定選單 DDS（split000:874912，1232×340 DXT5）新增 Xbox 手把預設；示意手把保留外部文字錨點，按實體位置對照，未驗證所有配置。請從原始 PAC 開始，預覽後另存。
- 主視窗「共用按鍵深度定位」唯讀掃描候選 PAC，包含重複來源，匯出字串與非 DDS 魔數候選。魔數可能誤判，不代表已解析格式或遊戲實際引用。
- 多貼圖測試仍須逐張另存，使用既有多 PAC 佇列；未新增自動多 DDS 批次修改。
- 修正主要視窗版本標題。Windows GUI 與 Xbox 正式圖尚待實機驗證。
