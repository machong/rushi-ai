"""Offline replay of reviewed synthetic questions only. No external calls."""
import argparse
import hashlib
import json
import os

from compare_local import LIMIT, TEMP, THINKING, ROOT, fingerprint, probes

REVIEWED = "98dc61272b95b98a521d0730c9a5ea5af94985769bba796eb64e61fafd85d29f"


def public_cases():
    rows = []
    for key, messages in probes():
        if not messages or messages[-1].get("role") != "user":
            raise ValueError("末条消息必须为用户合成题")
        rows.append((key, messages[-1]["content"]))
    digest = hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()
    if digest != REVIEWED:
        raise ValueError("合成题发生变化，请逐条复核后再更新清单")
    seen = set()
    for key, question in rows:
        if question in seen:
            continue
        seen.add(question)
        yield key, [dict(role="user", content=question)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=["1.7B", "4B"], help="省略时仅输出本机题单")
    args = parser.parse_args()
    rows = list(public_cases())
    if args.model:
        os.environ["HF_HUB_OFFLINE"] = "1"
        from mlx_lm import generate, load
        from mlx_lm.sample_utils import make_sampler
        model, tokenizer = load(str(ROOT / "models" / f"Qwen3-{args.model}-4bit"))
    for key, messages in rows:
        row = dict(case=key, input_sha256=fingerprint(messages))
        if args.model:
            prompt = tokenizer.apply_chat_template(messages, tokenize=False,
                                                   add_generation_prompt=True, enable_thinking=THINKING)
            row.update(model=args.model, answer=generate(
                model, tokenizer, prompt=prompt, max_tokens=LIMIT,
                sampler=make_sampler(temp=TEMP), verbose=False))
        else:
            row["question"] = messages[0]["content"]
        print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()
