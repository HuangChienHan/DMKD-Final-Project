以下為初版試聽包的歷史說明，僅適用於 output/argus-score-preview.zip 中的程式。目前專案請見 MUSIC.md。

# ARGUS 配樂試聽

這是 Demo 0–35 秒的配樂試作，包含僅供試聽的收尾。正式 Master、Demo 與 scripts/score.py 仍沿用原配樂。試聽 MP4 使用現有 Demo 畫面搭配全新混音，原片音軌沒有混入。

## 重建

需要 Python 3、NumPy 和 PATH 中的 FFmpeg。於專案根目錄執行以下命令。若使用現有虛擬環境，以 .venv/bin/python 取代 python3。

```sh
python3 generate_music.py
shasum -a 256 -c output/score-preview/SHA256SUMS
```

第二行用於核對原設定及相同軟體環境的結果。若只需要重新生成八個音效，執行 python3 generate_sound_effects.py。分軌及 WAV 試聽放在 output/score-preview。音訊包可以獨立生成 WAV，預覽畫面需搭配現有影片專案。於原專案執行 npm run studio，選 ScorePreview。此組合直接讀取 public/score-preview 的已閃避配樂、操作音效與原本五段旁白。

music-config.json 控制速度、和聲、混音及事件定位。harmony 的欄位依次為試聽秒數、和弦名、MIDI 音高與律動強度。cues 以鏡頭相對格數、portal 欄位或配音字詞定位。音效是後製提示。music-cues.json 記錄秒數與響度。七個分軌為進入配樂總線前的訊號。純配樂經過總線處理與響度校準，未做旁白閃避，音量高於影片內配樂。

試聽從 03:15 開始，03:50 結束。調查基調為 D 小調，每分鐘 96 拍。斷鏈處抽掉部分低音與琶音，之後加入較開闊的九和弦與雙聲道延遲。完整版本的後續段落待音色確認。
