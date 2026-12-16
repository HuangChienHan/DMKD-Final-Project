# ARGUS Investigation OS ｜ Project Blackbox

本目錄是獨立影片專案。本版已加入 ElevenLabs 英文旁白、對齊字幕、合成配樂和操作提示音效。Demo 已使用真實 iStaging、ARGUS 錄影與五份證據。M11 使用 Test D 錄影定格。原始資料在 source/，逐頁校對見 [ANALYSIS.md](ANALYSIS.md)，按鈕操作、錄影秒數與音軌缺件見 [ASSETS.md](ASSETS.md)。

## 預覽

建置環境為 Node 24、Python 3.13、FFmpeg 與 ffprobe（含 libx264）。已有 node_modules 時直接執行 npm run studio。全新安裝使用以下指令。

```sh
npm ci
npx remotion browser ensure
npm run check
npm run studio
```

開啟終端機顯示的網址。左側 Master 可巡覽全部 9000 格，Demo 為同一組場景的 2700 格，Scenes 可查看 M01–M13、D01–D14。拖動時間軸或以左右鍵逐格檢查。任意格輸出例如：

```sh
npx remotion still src/Root.tsx Master output/boundary.png --frame=5850
```

原頁已隨附。更換來源時，執行下列程序重建 2880×1620 PNG、文字座標及頁面縮圖。修改簡報後須人工核對框位與獨立圖檔。

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/extract_pdf.py
```

## 編輯

- [src/config/timeline.json](src/config/timeline.json) 控制場景和配音。start、duration 單位為格，結束格不含在區間內。改動接點須同步調整相鄰段落。各章起點及 Demo 邊界由驗證器鎖定。
- 母帶投影片的 source 記錄主素材，keys[].asset 指向實際顯示的 public 相對路徑。替換同名檔最簡單。keys[].frame 是段內格，region 為 [左,上,寬,高]，camera 為 [中心X,中心Y]，均以 500×234 正規化。zoom=1 顯示全圖。新增關鍵格時沿用同一影片路徑即可不中斷播放。研究圖表保留全圖背景，zoom 大於 1 時放大 region 指定的區域，倍率依可用寬高自動限制，換焦前回到全圖。錄影與文件使用原始倍率。
- [src/MasterVideo.tsx](src/MasterVideo.tsx) 含共用元件，style.css 控制樣式。圖表採原始高解析 PNG。可將圖檔路徑改為同版 SVG，重新檢查字型和位置。AnimatedCounter 與 AnimatedBarChart 可供重製圖表時使用。
- Demo 使用 [src/config/demo-edl.json](src/config/demo-edl.json) 與 [src/DemoStory.tsx](src/DemoStory.tsx)，操作限制見 [DEMO.md](DEMO.md)。M11 從 public/media/TestD.mp4 擷取第 7、12 秒，重點座標見 src/AnswerMarks.tsx。
- narration 以錄音實際內容為準，保留講稿術語。subtitles 的 from、to 是段內影格，to 不包含在內。keys[].wordIndex 是對齊字序。鏡頭以關鍵詞前 9 格開始轉場。
- 修改 src/config/mix.json 內 voice、music、effects 的增益即可獨立調音，0 為靜音。public/voiceover、music、audio 分別存放各段配音、配樂、操作提示音效。替換聲音後請同步更新對齊資料。
- 音訊剪輯、逐字時間及重建方式見 [AUDIO.md](AUDIO.md)。

## Demo 剪輯

D01–D14 是原配音段落，S01–S27 是共用的畫面剪輯，兩者可跨段。Demo 與母帶全程顯示英文和繁中雙語字幕。Dubbing.mp3 與原始配音雜湊相同，沿用剪輯後 WAV 和 source/aligned.json 逐字時間。S17–S24 的分界配合分類、AML、稽核及全域掃描語句微調。所有轉場包含於鏡頭時長內。

- start 與 frames 是 30 fps 下的 Demo 相對起點和鏡頭長度。cuts 每筆為 [來源起秒, 來源迄秒, 成片影格數, 選用來源]。預設使用 vr 或 web。相同起迄表示定格。FFmpeg 只輸出到 public/demo，不修改來源 MOV。
- camera 每筆為 [鏡頭內影格, 中心 x, 中心 y, 倍率]，依原片 2560×1500 座標平滑移動。相鄰兩格可做硬切。window 是嵌入網頁矩形，popup 是文件彈窗。座標皆為 [左, 上, 寬, 高]。portal.overlayAt 指定獨立錄影在 VR 上出現的格數，source 為獨立錄影秒數範圍，at 與 frames 是推進或拉回的起點與長度。S02、S16、S22 的網頁片段尾端與下一個獨立鏡頭的來源起點銜接。
- 五張文件使用原圖 943×2000 的 box，strips 是額外放大的條文標題。EV 是剪輯索引。compare 的 time 為原錄影定格秒數，box 為原生座標。統計註記位於網頁外的 EDITORIAL 標題區。
- 只調整相機或框位可直接預覽。更改 cuts、portal 片段、compare 時間或鏡頭長度後執行 npm run conform，亦可用 python3 scripts/conform.py S02 S03 單獨重剪，然後 npm run check。npm run studio 打開 Demo。輸出後執行 .venv/bin/python scripts/demo_review.py 檢視合成鏡頭，.venv/bin/python scripts/check_portals.py 檢查三次視窗合成。
- 需重建時保留 src/screen recording 的兩個原檔與 public/demo 裡的五張原圖。使用原始檔名，無需從上層複製照片。

## 母帶與擷取

```sh
npm run check
npm run master
npm run demo
npm run verify
```

Master 寫入 output/ARGUS_5min.mp4。Demo composition 僅供預覽。extract_demo.sh 從母帶擷取 [5850,8550)，以 H.264 lossless 保留解碼畫面，音訊存在時擷取 [195,285) 秒轉 AAC。部分硬體播放器對 lossless profile 支援有限，可用 VLC 播放。verify 檢查 1080p、30 fps、H.264、格數、視訊秒數、黑格與 Demo 解碼 SHA-256。檢查不涵蓋口語對齊、錄影真實性或語意，交付前仍需人工覆核。

使用 `.venv/bin/python scripts/review.py` 可重建 [逐鏡檢查圖](output/review.jpg)，包含各關鍵格後的停留畫面和兩個剪接邊界。
調整分段後先執行 `python3 scripts/sync.py`，再執行 `npm run subtitles` 可從同一組字幕時間輸出兩份英文 SRT，方便校對。另輸出 .zh-TW.srt、.bilingual.srt 與 .bilingual.json。英文由 source/aligned.json 的逐字內容產生，請勿手改 text。繁中在 timeline.json 的 subtitles[].zh 編輯。長句依語意分段，splitAtWord 記錄新字幕開頭的旁白字序（從 0 起算）。英文在上、繁中在下，不顯示句號，保留小數點。兩行共用字級，上限 44px，依較寬的一行一起縮小。執行 .venv/bin/python scripts/check_captions.py --files 可比對原錄音轉寫、對齊稿、JSON 與 SRT，並按段抽查兩行的安全邊界。

若使用 QuickTime 或手機播放，執行 `bash scripts/share_demo.sh` 可直接從母帶另存 ARGUS_90sec-share.mp4，H.264 High Profile 適合分享，會重新壓縮影像。逐格解碼比對則使用 ARGUS_90sec.mp4。

### 回覆重點與 Test D

M11 使用 src/screen recording/ 中的下午2.29.54.mov。保留原檔，以下命令可重建播放用影片。TestD 元件定格在第 210、360 格，略過等待時間。錄影沒有顯示 Chunk 編號，因此只框出實際可見的證據鏈狀態、稅籍編號與受益人。

```sh
ffmpeg -i src/screen*/*2.29.54.mov -vf fps=30 -frames:v 390 -an -c:v libx264 -crf 13 -preset fast -pix_fmt yuv420p -y public/media/TestD.mp4
```

在 src/AnswerMarks.tsx 修改框線。每筆為 [起格, 結束格不含, 左, 上, 寬, 高]，時間相對鏡頭起點，座標相對原片 (1860,180) 起算的 700×1100 回覆區縮至 60% 後的畫面。框線與錄影共用鏡頭變換。修改 S04、S12 切點或替換片源時需複查座標。S13 對照圖共用前後兩組標記。

## 電子配樂 C 版

音樂與音效的重建、設定、混音及驗證見 [MUSIC.md](MUSIC.md)。

## 原始錄影

三支 MOV 原始錄影由 Git LFS 管理。重新裁切前請安裝 Git LFS 並執行 `git lfs pull`。Studio 預覽使用已裁切的 public 素材。

## 右上角評分項目

[src/config/rubric.json](src/config/rubric.json) 對照[課程評分標準](https://hackmd.io/@lydia-hmlin/ByDG2XTymg)與簡報各頁的英文短標。Rubric 編號表示項次，Bonus 表示對應選做內容，未列配分。開場、團隊及 Demo 參照第七項影片結構，大綱對應第六項報告結構。Demo 依 EDL 鏡頭切換技術項目，證據 ID、後製和合成說明保留在左側標題旁。

新增場景或鏡頭時要同步更新對照表。執行 `npm run check` 檢查覆蓋範圍，渲染後以 `.venv/bin/python scripts/rubric_review.py` 產生 `output/rubric-review.jpg`。
