import json
from threading import BoundedSemaphore
from typing import Literal
from pydantic import BaseModel, ConfigDict


class Focus(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    focus: Literal["action","missed","extra","success"]


SLOTS = BoundedSemaphore(2)


def choose(app, category, options):
    if not SLOTS.acquire(blocking=False):
        return None
    try:
        return _choose(app,category,options)
    finally:
        SLOTS.release()


def _choose(app, category, options):
    if "TRAINING_COACH" in app.config:
        return app.config["TRAINING_COACH"](category, options)
    if not app.config.get("OPENAI_API_KEY"):
        return None
    from openai import OpenAI
    with OpenAI(api_key=app.config["OPENAI_API_KEY"],base_url="https://api.openai.com/v1",
                max_retries=0,timeout=15) as client:
        response = client.responses.parse(model=app.config["MODEL_NAME"],store=False,
            instructions="你是防詐教練。從下列候選解說或問題中挑一個最值得優先複習的 focus，優先避免個資或金錢損失。",
            input=json.dumps(dict(category=category,options=options),ensure_ascii=False),
            text_format=Focus,max_output_tokens=100)
        return response.output_parsed.focus if response.status == "completed" else None


def explain(app,item,marks):
    public, correct, _, lesson = item
    labels = {o["id"]:o["text"] for k in ("action_options","signal_options") for o in public[k]}
    options = {}
    if not marks["action_correct"]:
        options["action"] = "較安全的做法是「" + labels[correct] + "」。"
    if marks["missed_signal_ids"]:
        options["missed"] = "你漏看了「" + "、".join(labels[k] for k in marks["missed_signal_ids"]) + "」。"
    if marks["extra_signal_ids"]:
        options["extra"] = "「" + "、".join(labels[k] for k in marks["extra_signal_ids"]) + "」本身不足以判斷風險。"
    if not options:
        options["success"] = "你選對了安全行動，也找出了全部風險。"
    if len(options)>1:
        try:
            focus = choose(app,public["category"],options.copy())
            if focus in options:
                rest = "".join(v for k,v in options.items() if k != focus)
                return dict(mode="ai",text=options[focus]+rest+lesson)
        except Exception:
            pass
    return dict(mode="fallback",text="".join(options.values())+lesson)


