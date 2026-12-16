"""Whisper DTW forced alignment with corrected script tokens on edited WAVs."""
import json, torch, whisper
from pathlib import Path
from whisper.timing import find_alignment
from whisper.tokenizer import get_tokenizer

torch.set_num_threads(4)
model=whisper.load_model("base", device="cpu")
tokenizer=get_tokenizer(True,language="en",task="transcribe")
result={}
for s in json.load(open("src/config/timeline.json")):
    audio=whisper.load_audio("public/"+s["audio"])
    assert len(audio)<=480000
    mel=whisper.log_mel_spectrogram(whisper.pad_or_trim(audio))
    with torch.no_grad():
        aligned=find_alignment(model,tokenizer,tokenizer.encode(" "+s["narration"]),mel,len(audio)//160)
    words=[]
    for w in aligned:
        if not w.word.startswith(" ") and words:
            words[-1]["word"]+=w.word
            words[-1]["end"]=float(w.end)
        else:
            words.append(dict(word=w.word.strip(),start=float(w.start),end=float(w.end)))
    assert " ".join(w['word'] for w in words)==s["narration"]
    print(s["id"],len(words),words[0],words[-1],flush=True)
    result[s["id"]]=words
    Path("source/aligned.json").write_text(json.dumps(result,indent=2))
