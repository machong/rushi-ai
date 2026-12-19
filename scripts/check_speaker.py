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


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--explicit", action="store_true")
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler

    config = json.loads((ROOT / "configs/model.json").read_text())
    model, tokenizer = load(str(ROOT / config["local_path"]))
    for index, (condition, messages) in enumerate(cases(args.explicit)):
        prompt = tokenizer.apply_chat_template(messages, tokenize=False,
                                               add_generation_prompt=True, enable_thinking=False)
        answer = generate(model, tokenizer, prompt=prompt, max_tokens=384,
                          sampler=make_sampler(temp=0), verbose=False)
        print(index // len(CONDITIONS), condition, answer)
