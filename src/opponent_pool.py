#!/usr/bin/env python3
"""对手池生成器原型：按 LoH 第17期 Top300 聚合分布采样陪练对手。

口径见 README.md。只用聚合分布，不含任何玩家原始样本。
面板用 p10/median/p90 分位插值采样；技能按携带率独立伯努利采样
（技能间相关性未建模，是已知限制）；21 个缺样本技能标 unknown 不猜。
"""
import argparse, json, random, sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "distribution-loh17.json"


def load(path=DATA):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sample_stat(rng, p10, median, p90):
    """分位插值：u~U(0,1)，分段线性，尾部按 p10-p90 斜率外推并钳制。"""
    u = rng.random()
    if u < 0.1:
        v = p10 - (median - p10) * (0.1 - u) / 0.4
    elif u < 0.5:
        v = p10 + (median - p10) * (u - 0.1) / 0.4
    elif u < 0.9:
        v = median + (p90 - median) * (u - 0.5) / 0.4
    else:
        v = p90 + (p90 - median) * (u - 0.9) / 0.4
    return max(1, round(v))


def sample_horse(rng, dist, group):
    pct = group["stats_percentiles"]
    stats = [sample_stat(rng, pct["p10"][i], pct["median"][i], pct["p90"][i]) for i in range(5)]
    unknown = set(dist["unknown_skill_ids"])
    skills = []
    for fam in group["skill_families"]:
        if rng.random() < fam["rate"]:
            sid = fam["skill_id"]
            if "variants" in fam:
                sid = rng.choices([v["skill_id"] for v in fam["variants"]],
                                  weights=[v["share"] for v in fam["variants"]])[0]
            skills.append({"skill_id": sid,
                           "name": dist["skill_names"].get(str(sid), ""),
                           "unknown": sid in unknown})
    inherited = [{"skill_id": x["skill_id"], "unknown": x["skill_id"] in unknown}
                 for x in group["inherited"] if rng.random() < x["rate"]]
    return {"card_id": group["card_id"], "card_name": group["card_name"],
            "style": group["style"], "style_name": dist["style_names"][str(group["style"])],
            "stats": dict(zip(dist["stat_names"], stats)),
            "skills": skills, "inherited_skills": inherited}


def generate(dist, n_teams=1, seed=None, mode="comp"):
    """mode=comp 按真实配队组合权重采样整队；mode=independent 按组 n 独立采样。"""
    rng = random.Random(seed)
    by_key = {(g["card_id"], g["style"]): g for g in dist["groups"]}
    teams = []
    for _ in range(n_teams):
        if mode == "comp":
            comp = rng.choices(dist["comps"], weights=[c["teams"] for c in dist["comps"]])[0]
            members = [by_key[(m["card"], m["style"])] for m in comp["members"]]
        else:
            members = rng.choices(dist["groups"], weights=[g["n"] for g in dist["groups"]], k=3)
        teams.append([sample_horse(rng, dist, g) for g in members])
    return {"schema": "uma-opponent-pool/pool-1", "seed": seed, "mode": mode,
            "source_event": dist["source"]["event"], "teams": teams}


def main(argv=None):
    ap = argparse.ArgumentParser(description="按真实聚合分布生成陪练对手池")
    ap.add_argument("--teams", type=int, default=1)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--mode", choices=["comp", "independent"], default="comp")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    pool = generate(load(), args.teams, args.seed, args.mode)
    text = json.dumps(pool, ensure_ascii=False, indent=1)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
