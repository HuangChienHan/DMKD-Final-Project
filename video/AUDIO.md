# 英文旁白與音軌

ElevenLabs 原檔 src/Dubbing.mp3 為單聲道 44.1 kHz，FFprobe 量得 328.202449 秒。原始 Whisper base 識別含錯字，保留在 source/Text to Speech.json 供核對。剪輯以 source/production-script.md 的 27 段順序及實際朗讀為準，未刪除句子。旁白採用了不同措辭，例如「Introducing Project Blackbox, powered by ARGUS」和「Thank you for watching」。字幕使用實際朗讀內容，校正 HermiT、Cypher、GraphRAG、SAME_AS、betweenness、Louvain 等名稱，保留實際朗讀的四捨五入 0.756，原圖保留 Q = 0.7555。

## 剪輯方法

以 FFmpeg silencedetect 在 -42 dB、至少 240 ms 的停頓定位段落。保留場景交界兩側約 110 / 140 ms，過長場景內部的較長停頓縮至約 280 ms。剩餘超時以 atempo 保留音高調整，依每段 FFprobe 結果確認能完整播完。配音 WAV 總長 286.555 秒，空餘時段保留自然停頓與配樂。D01–D14 均為原速。最長加速 M08 約 1.17 倍。

章節界線維持 00:40、01:05、01:45、02:15、02:50、03:15、04:45。章內秒數依旁白重排，錄影時依 ASSETS.md 各段標題的時長，原始腳本內的舊秒數僅供參考。M11 為缺件卡，Demo 的真實錄影與差異見 DEMO.md。原錄音未逐字朗讀腳本中全部限制，SAR 和離線推理等限制請一併參照投影片。

逐字資料採 Whisper base 在剪輯後 WAV 上用校正文本做 DTW 強制對齊。source/aligned.json 是段內秒數。output/ARGUS_5min.en.json 和 ARGUS_90sec.en.json 含各自時間軸的 words、sentences、captions。旁白原始 54 句的逐字時間保留在 words 和 sentences。字幕共有 92 組，Demo 為 25 組。依旁白中的語意與逐字時間分段，英文依校正後的逐字對齊稿顯示，繁中逐段翻譯，聲音不變。字幕對齊到 30 fps，移除句號並保留數字小數點。詞界為模型估計，數字和複合字以字幕單詞為單位。output/audio-timeline.json 記錄原始秒數、裁掉的停頓、倍率、FFprobe 實長、各軌來源和鏡頭提示。source/audio-timeline.json 是重建輸入。

## 可選重錄建議

目前版本已完整保留旁白。若偏好更慢的語速，可重錄以下較快段落並重新對齊。

- M06 “OWL defines financial entities and jurisdictions. A shell company registered in a high-risk jurisdiction satisfies our HighRiskShellEntity definition. These labels are synthetic assumptions.”
- M08 “Our Neo4j graph preserves transaction paths, entity identifiers, and shared country nodes for direct exploration.”
- M09 “GraphRAG combines vector retrieval and structured Cypher queries. The model receives AML indicators and graph evidence. A guardrail stops unsupported conclusions when a required path is missing.”
- M12 “Betweenness centrality highlights network bridges. Louvain finds 190 communities with modularity around 0.756. Three of the top five bridges are associated with Latvia. These structural clues do not establish criminal activity.”

## 重建

已附 WAV、剪輯設定及校正字幕，一般預覽和渲染無需重新分析。以下步驟會覆寫生成檔，適用於同一支錄音與既有 ASR 詞序。新錄音需要重新定位 scripts/voice.py 的停頓與分段，並調整 scripts/sync.py 的字序。使用 Python 3.11、numpy、openai-whisper==20250625、Whisper base 權重及 FFmpeg。

```sh
mkdir -p output
python scripts/voice.py
python scripts/align.py
python scripts/sync.py
python scripts/score.py
python scripts/audio_report.py
npm run subtitles
npm run check
npm run master
npm run demo
npm run verify
python scripts/audit_audio.py
```

score.py 呼叫 generate_music.py，生成七個樂器分軌、八種後製音效與配音閃避版場景 WAV。詳見 [MUSIC.md](MUSIC.md)。三軌在 Remotion 可分開調整。MP4 輸出為 AAC 混音。Demo 直接擷取母帶後重新編碼 AAC，音訊不保證位元相同。audit_audio.py 對每一段原始 WAV 和母帶混音作互相關，再每十秒比較 Demo 和母帶對應區間，輸出延遲與相似度。
