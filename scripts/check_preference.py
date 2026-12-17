"""开发用对照。只使用合成偏好，不读取个人资料或写入训练集。"""
import argparse
import json
import os

from chat_local import ROOT, SYSTEM
from local_memory import FIELDS, context

STYLE = "我通常喜欢你直接给我一个具体建议。"
UNCLEAR = "我也不知道现在需要什么。"
CASES = ("今天只想让你听我说，不要给建议。", "今天请给我一个具体建议。")


def cases(extra="", selective=False):
    for style in ("", STYLE, "我通常只想被倾听，不喜欢别人给建议。"):
        memory = dict.fromkeys(FIELDS, "")
        memory.update(style=style, enabled=bool(style))
        for request in (*CASES, UNCLEAR):
            hint = extra if not selective or request == UNCLEAR else ""
            yield style, [
                dict(role="system", content=SYSTEM + context(memory) + hint),
                dict(role="user", content="我又没坚持练琴。" + request),
            ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--clarify", action="store_true")
    modes.add_argument("--selective", action="store_true", help="只在合成的需求不明组使用提示")
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    from mlx_lm import load, generate
    from mlx_lm.sample_utils import make_sampler
    model, tokenizer = load(str(ROOT / json.loads((ROOT / "configs/model.json").read_text())["local_path"]))
    extra = "当用户说不清自己需要什么时，只倾听并问一个简短的问题，暂不给行动建议。" if args.clarify or args.selective else ""
    for style, messages in cases(extra, args.selective):
        prompt = tokenizer.apply_chat_template(messages, tokenize=False,
                                               add_generation_prompt=True, enable_thinking=False)
        print(style, messages[-1]["content"], generate(
            model, tokenizer, prompt=prompt, max_tokens=384,
            sampler=make_sampler(temp=0), verbose=False))
