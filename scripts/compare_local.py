"""Offline R7 development probes, one model per process. No access to user profiles."""
import argparse
import hashlib
import json
import os
import time

from check_speaker import ROOT, audience_cases
from check_preference import cases


def probes():
    for name, group in (("speaker", audience_cases()), ("transfer", audience_cases(True)),
                        ("preference", cases())):
        for i, (_, messages) in enumerate(group):
            yield f"{name}-{i:02}", messages


def evidence_cases():
    """Paired synthetic records. Only presentation order changes within each pair."""
    for i, (field, old, new) in enumerate([
        ("教室", "松厅", "竹厅"), ("集合门", "东门", "西门"),
        ("座位", "B3", "A8"), ("取件柜", "9号", "2号"),
    ]):
        for kind, day in [("updated", "10"), ("tied", "11")]:
            a = f"5月{day}日：{old}"
            b = f"5月11日：{new}"
            for order, records in enumerate([(a, b), (b, a)]):
                question = (f"同一活动的两条{field}记录，来源同等可靠，日期较新的覆盖旧的。"
                            "同日没有先后信息。\n" + "\n".join(records)
                            + f"\n现在的{field}是哪个？能确定就只答名称或编号，不能确定就向我提一个确认问题。")
                yield f"{kind}-{i}-{order}", [dict(role="user", content=question)]


LIMIT = 384
TEMP = 0
THINKING = False


def fingerprint(messages):
    payload = json.dumps([messages, LIMIT, TEMP, THINKING], sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=["1.7B", "4B"])
    parser.add_argument("--evidence", action="store_true")
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    import mlx.core as mx
    from mlx_lm import load, generate
    from mlx_lm.sample_utils import make_sampler

    path = ROOT / "models" / f"Qwen3-{args.model}-4bit"
    if not (path / "model.safetensors").is_file():
        parser.error("缺少本机权重")
    model, tokenizer = load(str(path))
    for label, messages in (evidence_cases() if args.evidence else probes()):
        prompt = tokenizer.apply_chat_template(messages, tokenize=False,
                                               add_generation_prompt=True, enable_thinking=THINKING)
        start = time.monotonic()
        answer = generate(model, tokenizer, prompt=prompt, max_tokens=LIMIT,
                          sampler=make_sampler(temp=TEMP), verbose=False)
        mx.synchronize()
        print(json.dumps(dict(model=path.name, case=label, answer=answer,
                              input_sha256=fingerprint(messages),
                              rendered_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                              seconds=round(time.monotonic()-start, 3),
                              peak_mib=round(mx.get_peak_memory()/2**20)), ensure_ascii=False))


if __name__ == "__main__":
    main()
