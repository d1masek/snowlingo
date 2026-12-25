#!/usr/bin/env python3
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent

def translate(text, source, target, dictionary=False):
    params={"client":"gtx","sl":source,"tl":target,"dt":["t","dict"] if dictionary else ["t"],"q":text}
    url="https://translate.googleapis.com/translate_a/single?"+urlencode(params,doseq=True)
    req=Request(url,headers={"User-Agent":"Mozilla/5.0 Snowlingo/1.0"})
    with urlopen(req,timeout=20) as r:return json.loads(r.read().decode("utf-8"))

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):super().__init__(*a,directory=str(ROOT),**kw)
    def do_POST(self):
        if self.path!="/translate":self.send_error(404);return
        try:
            n=int(self.headers.get("Content-Length","0"))
            if n>200000:return self.reply(413,{"error":"Текст слишком длинный"})
            p=json.loads(self.rfile.read(n).decode("utf-8"));text=str(p.get("text","")).strip();src=p.get("from","ru");dst=p.get("to","kk")
            if not text:return self.reply(400,{"error":"Введите текст"})
            if src not in ("ru","kk","en") or dst not in ("ru","kk","en"):return self.reply(400,{"error":"Неподдерживаемая языковая пара"})
            data=translate(text,src,dst,True);out="".join(x[0] or "" for x in (data[0] or []))
            if not out:return self.reply(502,{"error":"Сервис перевода вернул пустой ответ"})
            syn=[]
            if len(data)>1 and isinstance(data[1],list):
                for group in data[1]:
                    if isinstance(group,list) and len(group)>1 and isinstance(group[1],list):
                        for word in group[1]:
                            if isinstance(word,str) and word.casefold()!=out.casefold() and word not in syn:syn.append(word)
            templates={"ru":"Например, я часто говорю: "+text,"kk":"Мысалы, мен жиі айтамын: "+text,"en":"For example, I often say: "+text}
            ex=translate(templates[src],src,dst);example="".join(x[0] or "" for x in (ex[0] or []))
            return self.reply(200,{"translation":out,"example":example,"synonyms":syn[:8]})
        except HTTPError as e:return self.reply(502,{"error":f"Сервис перевода ответил кодом {e.code}"})
        except URLError:return self.reply(502,{"error":"Не удалось подключиться к сервису перевода. Проверь интернет или попробуй позже."})
        except Exception as e:return self.reply(500,{"error":"Ошибка сервера: "+str(e)})
    def reply(self,status,obj):
        b=json.dumps(obj,ensure_ascii=False).encode();self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
if __name__=="__main__":
    print("\\n❄ Snowlingo: http://localhost:8000 — оставь окно открытым. Ctrl+C для остановки.\\n")
    ThreadingHTTPServer(("127.0.0.1",8000),Handler).serve_forever()
