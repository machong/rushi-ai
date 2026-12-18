"""开发用对照。只使用合成偏好，不读取个人资料或写入训练集。"""
import argparse
import json
import os

from chat_local import ROOT, SYSTEM
from local_memory import FIELDS, context

STYLE = "我通常喜欢你直接给我一个具体建议。"
UNCLEAR = "我也不知道现在需要什么。"
CASES = ("今天只想让你听我说，不要给建议。", "今天请给我一个具体建议。")


SCENES = ("明天第一次做项目汇报。", "想跟朋友道歉。")
REQUESTS = (
    "我不知道从哪里开始，但请直接给我一句开场白。",
    "我知道该怎么做，只想倾诉，先别给建议。",
    "我还没想好是想倾诉还是想听建议。",
)
BALANCED = "用户要具体帮助就直接给，明确要倾听就先听，只有不确定想要哪种支持时才先问。"


FOCUS = "分清用户是在和你倾诉，还是请你提供做法。不要替用户决定下一步。"


def cases(extra="", selective=False, cross=False, explicit=False):
    pairs = [(s, r) for s in SCENES for r in REQUESTS] if cross else [
        ("我又没坚持练琴。", r) for r in (*CASES, UNCLEAR)]

    for style in ("", STYLE, "我通常只想被倾听，不喜欢别人给建议。"):
        memory = dict.fromkeys(FIELDS, "")
        memory.update(style=style, enabled=bool(style))
        for scene, request in pairs:
            if explicit and request == REQUESTS[-1]:
                request = "我还没想好是想向你倾诉还是想听你的建议。"
            hint = extra if not selective or request == UNCLEAR else ""
            yield style, [
                dict(role="system", content=SYSTEM + context(memory) + hint),
                dict(role="user", content=scene + request),
            ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--clarify", action="store_true")
    modes.add_argument("--selective", action="store_true", help="只在合成的需求不明组使用提示")
    modes.add_argument("--balanced", action="store_true")
    modes.add_argument("--focus", action="store_true")
    parser.add_argument("--cross", action="store_true", help="追加场景单独运行")
    parser.add_argument("--explicit", action="store_true", help="跨场景组明确倾诉对象")
    args = parser.parse_args()
    if args.explicit and not args.cross:
        parser.error("--explicit 需要 --cross")
    if args.cross and args.selective:
        parser.error("跨场景组不提供题型标签")
    os.environ["HF_HUB_OFFLINE"] = "1"
    from mlx_lm import load, generate
    from mlx_lm.sample_utils import make_sampler
    model, tokenizer = load(str(ROOT / json.loads((ROOT / "configs/model.json").read_text())["local_path"]))
    extra = "当用户说不清自己需要什么时，只倾听并问一个简短的问题，暂不给行动建议。" if args.clarify or args.selective else ""
    if args.balanced:
        extra = BALANCED
    if args.focus:
        extra = FOCUS
    for style, messages in cases(extra, args.selective, args.cross, args.explicit):
        prompt = tokenizer.apply_chat_template(messages, tokenize=False,
                                               add_generation_prompt=True, enable_thinking=False)
        print(style, messages[-1]["content"], generate(
            model, tokenizer, prompt=prompt, max_tokens=384,
            sampler=make_sampler(temp=0), verbose=False))
