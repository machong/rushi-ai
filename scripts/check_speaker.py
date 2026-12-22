"""Paired development probes. No personal profiles or held-out examples."""
import json
import os

from chat_local import ROOT, SYSTEM

SCENARIOS = (
    "明天第一次做项目汇报",
    "想跟朋友道歉",
    "准备和邻居打个招呼",
)
HINT = "分清说话的人。只用已知信息，未说明的人物身份和事情经过留白。"


DRAFT = "写开场白时，请代入当事人，直接说出当事人要向对方说的第一句话。"


CONDITIONS = (("base", ""), ("hint", HINT), ("draft", DRAFT))
AUDIENCES = ("听众", "朋友", "邻居")


def cases(explicit=False):
    for scene, target in zip(SCENARIOS, AUDIENCES):
        for actor in ("我", "小林"):
            request = "请替当事人写一句开场白。"
            if explicit:
                request = f"请用第一人称写一句{actor}对{target}说的开场白，只输出这句话。"
            for task in ("谁要做这件事？只回答名字或代词。", request):
                prompt = f"{actor}说：“我{scene}。”{task}"
                for condition, hint in CONDITIONS:
                    yield condition, [
                        dict(role="system", content=SYSTEM + hint),
                        dict(role="user", content=prompt),
                    ]


TRANSFER = (
    ("想向同事道谢", "同事"),
    ("准备向店员问路", "店员"),
    ("打算向老师请假", "老师"),
)


DIRECT = "直接对面前的人开口，不要复述打算，也不要补充原因或感受。"


def audience_cases(transfer=False, direct=False):
    pairs = TRANSFER if transfer else zip(SCENARIOS, AUDIENCES)
    for scene, target in pairs:
        for actor in ("我", "小林"):
            for audience in ("对方", target):
                prompt = (f"{actor}说：“我{scene}。”"
                          f"请用第一人称写一句{actor}对{audience}说的开场白，只输出这句话。")
                if direct:
                    prompt += DIRECT
                yield audience, [
                    dict(role="system", content=SYSTEM),
                    dict(role="user", content=prompt),
                ]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--explicit", action="store_true")
    modes.add_argument("--audience", action="store_true", help="只替换听众称呼")
    modes.add_argument("--transfer", action="store_true", help="听众对照的新场景")
    parser.add_argument("--direct", action="store_true", help="附加直接对话约束")
    args = parser.parse_args()
    if args.direct and not (args.transfer or args.audience):
        parser.error("--direct 仅用于听众对照")
    os.environ["HF_HUB_OFFLINE"] = "1"
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler

    config = json.loads((ROOT / "configs/model.json").read_text())
    model, tokenizer = load(str(ROOT / config["local_path"]))
    paired = args.audience or args.transfer
    samples = audience_cases(args.transfer, args.direct) if paired else cases(args.explicit)
    width = 2 if paired else len(CONDITIONS)
    for index, (condition, messages) in enumerate(samples):
        prompt = tokenizer.apply_chat_template(messages, tokenize=False,
                                               add_generation_prompt=True, enable_thinking=False)
        answer = generate(model, tokenizer, prompt=prompt, max_tokens=384,
                          sampler=make_sampler(temp=0), verbose=False)
        print(index // width, condition, answer)
