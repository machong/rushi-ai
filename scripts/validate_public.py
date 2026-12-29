"""Offline check for R7 public responses. Never sends requests or prints answers."""
import argparse
import json
from pathlib import Path

from public_probes import fingerprint, public_cases

FIELDS = {"case", "model", "input_sha256", "answer"}


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("重复字段")
    return result


def validate(lines, model):
    expected = {key: fingerprint(messages) for key, messages in public_cases()}
    seen = set()
    if not model.strip():
        raise ValueError("缺少模型标识")
    for number, line in enumerate(lines, 1):
        row = json.loads(line, object_pairs_hook=unique_keys)
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise ValueError(f"第 {number} 行字段不匹配")
        if not all(isinstance(v, str) and v.strip() for v in row.values()):
            raise ValueError(f"第 {number} 行字段必须为非空文本")
        key = row["case"]
        if key in seen or key not in expected:
            raise ValueError(f"第 {number} 行题号重复或未知")
        if row["model"] != model or row["input_sha256"] != expected[key]:
            raise ValueError(f"第 {number} 行模型或输入摘要不匹配")
        seen.add(key)
    if seen != expected.keys():
        raise ValueError(f"缺少 {len(expected)-len(seen)} 题")
    return len(seen)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("results", type=Path)
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    try:
        with args.results.open(encoding="utf-8") as stream:
            count = validate(stream, args.model)
    except ValueError as error:
        parser.error(str(error))
    print(f"{count} 条记录格式与题单匹配，未验证调用来源或答案质量")
