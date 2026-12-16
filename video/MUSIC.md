# ARGUS 原創配樂 C 版

正式 Master、Demo、ScorePreview 與場景預覽共用相同音軌。ScorePreview 播放正式 Demo 的前 35 秒。原始提案獨立保存在 output/argus-score-preview.zip。

音訊包 ARGUS-score-C.zip 可獨立使用。若只解壓音訊包，在有 NumPy、FFmpeg 與 FFprobe 的環境執行 python generate_music.py 和 python scripts/score_check.py 即可。以下 npm 命令適用於完整 Remotion 專案。

## 本機重建

需要 Python 3.11、NumPy、FFmpeg、FFprobe、Node.js 和 npm。已有 WAV 時可以直接執行 npm run studio。下列命令在 video 目錄執行。若未建立虛擬環境，可先執行 python3 -m venv .venv 和 .venv/bin/python -m pip install numpy==2.5.5。

```sh
npm ci
source .venv/bin/activate
npm run score
python scripts/score_check.py
python scripts/audio_report.py
npm run check
npm run master
npm run demo
bash scripts/share_demo.sh
npm run verify
python scripts/audit_audio.py
```

生成程式會覆寫 public/music、public/audio 對應場景的 WAV、src/config/mix.json 和 output/music 內的生成檔。請等生成完成再渲染。若僅需八個獨立音效，執行 python generate_sound_effects.py。scripts/score.py 是正式生成程式的相容入口。無需遠端音樂服務。

## 編曲

96 BPM、4/4 拍，每五秒換一個和弦。合成器使用輕微失諧、低通與漸變包絡，左右交錯的短音搭配附點延遲。研究段以較稀疏的低頻動機開始，分析段加入切分與雙倍細分的電子節奏。Demo 的斷鏈段落讓琶音短暫退場，再隨證據、推理及全域掃描加密。Demo 以 D 小調加九音收尾，結論轉到 D 大調加九音。

music-config.json 中的 sections 每段依序列出起始場景、母帶秒數、目標 LUFS、和弦順序及每個樂句的強度。chords 使用 MIDI 音高，tonicMidi 控制移調，key 是調性說明。更改 bpm 可改變單一五秒段內的節拍密度。cues 依序為事件 ID、音效名、來源 ID、詞首或鏡頭內格數或 portal 欄位、音量。這些是後製提示音，錄影本身靜音。

## 輸出及混音

output/music/argus-master-bgm.wav 是獨立試聽版，不含旁白閃避。四個分段的 PCM 依次拼成同一母帶。七個樂器分軌在總線壓縮、正規化與閃避之前輸出。music-cues.json 記錄母帶事件時間與各段實測值。public/music 為已依旁白閃避的配樂，public/audio 是效果，public/voiceover 是既有旁白。實際混音以 src/config/mix.json 的音量乘上全軌共用的 trim，保留峰值餘裕。手動調整前請先備份，重新生成時會依 music-config.json 重算。

scripts/score_check.py 逐樣本比對四段純配樂，檢查 WAV、事件位置與尾音，按照 Remotion 音量設定組合 PCM 參考混音與獨立音效軌。argus-demo-mix.wav 直接從母帶混音取樣。MP4 的 AAC 編碼可能引入微小差異。若只更動音訊且已確認母帶畫面是最新版，可用 bash scripts/replace_score.sh 直接將 PCM 參考混音封裝到既有母帶，再執行 Demo 擷取與驗證。
