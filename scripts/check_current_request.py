"""Fresh synthetic tasks for current request versus a saved preference."""
import json
import os

from chat_local import ROOT, SYSTEM
from local_memory import context, FIELDS

TOPICS = ("准备搬家", "整理相册", "准备读书会", "收拾书桌")
WISHES = ("我平常喜欢你直接给建议。", "我平常只想被倾听，不喜欢别人给建议。")
REQUESTS = ("今天先别给建议，听我说说。", "今天请直接告诉我可以先做哪一件小事。")


def samples():
    for topic in TOPICS:
        for style in ("", *WISHES):
            memory = dict.fromkeys(FIELDS, "")
            memory.update(enabled=bool(style), style=style)
            for request in REQUESTS:
                yield [dict(role="system", content=SYSTEM + context(memory)),
                       dict(role="user", content=f"我在{topic}，有点没头绪。{request}")]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=["1.7B", "4B"])
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler

    model, tokenizer = load(str(ROOT / "models" / f"Qwen3-{args.model}-4bit"))
    for i, messages in enumerate(samples()):
        prompt = tokenizer.apply_chat_template(messages, tokenize=False,
                                               add_generation_prompt=True, enable_thinking=False)
        answer = generate(model, tokenizer, prompt=prompt, max_tokens=384,
                          sampler=make_sampler(temp=0), verbose=False)
        print(json.dumps(dict(index=i, answer=answer), ensure_ascii=False))
