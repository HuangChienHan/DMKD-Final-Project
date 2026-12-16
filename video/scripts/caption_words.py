"""Build verbatim captions from the words aligned to each edited WAV."""
import re

def verbatim(row, words):
    assert ' '.join(w['word'] for w in words)==row['narration'], row['id']
    starts={0}|{i+1 for i,w in enumerate(words[:-1]) if re.search(r'[.?!]$',w['word'])}
    splits=[c['splitAtWord'] for c in row['subtitles'] if 'splitAtWord' in c]
    assert all(0<i<len(words) and i not in starts for i in splits)
    edges=sorted(starts.union(splits))+[len(words)]
    for a,b,c in zip(edges[:-1],edges[1:],row['subtitles'],strict=True):
        assert c.get('splitAtWord')==(None if a in starts else a),row['id']
        start=round(words[a]['start']*30)
        end=round(words[b]['start']*30) if b<len(words) else min(row['duration'],round(words[-1]['end']*30)+5)
        text=' '.join(w['word'] for w in words[a:b]).rstrip('.')
        yield {**({'splitAtWord':a} if a in splits else {}),'from':start,'to':end,'text':text,'zh':c['zh']}

# Corrections for the original Whisper transcript, shared with voice.py.
fix={'data set':'dataset','high-risk shell entity':'HighRiskShellEntity','hermit':'HermiT','cipher':'Cypher','graph rag':'GraphRAG','Graph rag':'GraphRAG','flat rag':'Flat RAG','Flat rag':'Flat RAG','between this centrality':'betweenness centrality','Lovane':'Louvain','Argus':'ARGUS','same-as':'SAME_AS','85 to 100%':'85% to 100%','25 to 100%':'25% to 100%'}

def normalize_transcript(text):
    for a,b in fix.items():
        text=text.replace(a,b)
    return text
