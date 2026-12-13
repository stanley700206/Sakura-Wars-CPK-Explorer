# Sakura Wars CPK Explorer v0.1.1
Windows 11 唯讀工具。保留 v0.1.0 CPK 掃描、搜尋、報告及取出功能。新增 PACx402L split LZ4 解壓、DDS DXT1/3/5 掃描、預覽、縮放、DDS/PNG/全部 PNG ZIP 匯出。可直接開啟 PAC 或雙擊 CPK 清單中的 PAC。原始檔不修改。貼圖以區塊及解壓偏移識別，尚非完整具名 PAC 目錄解析。其他 PAC 版本、CRILAYLA、GNF 解碼及重新封包尚未支援。單一 PAC/解壓區塊上限 256 MiB。

將本包檔案上傳既有 GitHub repository，更新 .github/workflows/build.yml，Actions > Build Windows EXE > Run workflow > main，完成後從 Artifacts 下載 EXE。使用者無須安裝 Python。測試使用五個真實 PAC 樣本，成功解出 11 張 DDS；樣本未包含於本包。Windows GUI 及 Actions 尚待實測。
