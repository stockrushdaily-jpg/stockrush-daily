#!/usr/bin/env python3
"""Make a teaser-list Reel draft: red headline, numbered rows that reveal one by one, comment prompt.
Usage: make_list.py NAME OUT_DIR   (NAME = ai5 or chain5). No prices, only what each company does.
Nothing is posted."""
import json, os, sys

LISTS = {
    "ai5": {
        "title": ["5 AI STOCKS", "AND WHAT THEY DO"], "sub": "#5 isn't even a chip company",
        "hook": "Five A.I. stocks, and what each one actually does. Number five isn't even a chip company.",
        "rows": [["NVDA", "Nvidia", "Designs AI chips", "designs the chips that train A.I."],
                 ["TSM", "TSMC", "Manufactures them", "manufactures those chips in its factories"],
                 ["MSFT", "Microsoft", "Rents AI cloud", "rents out A.I. computing through its cloud"],
                 ["PLTR", "Palantir", "AI data software", "sells software that puts A.I. to work on company data"],
                 ["VRT", "Vertiv", "Cools data centers", "keeps A.I. data centers powered and cool"]],
        "cap_head": "5 AI stocks and what each one actually does 🤖👇",
        "tags": "#aistocks #stockstowatch #artificialintelligence #stockmarket #investing",
    },
    "chain5": {
        "title": ["THE AI CHIP", "CHAIN IN 5 STOCKS"], "sub": "From chip machine to AI server",
        "hook": "Here's how an A.I. chip goes from machine to server, in five stocks.",
        "rows": [["ASML", "ASML", "Builds chip machines", "builds the machines that print chips"],
                 ["TSM", "TSMC", "Makes the chips", "uses those machines to make the chips"],
                 ["NVDA", "Nvidia", "Designs the GPUs", "designs the A.I. chips TSMC makes"],
                 ["MU", "Micron", "Makes AI memory", "makes the memory that sits next to them"],
                 ["DELL", "Dell", "Builds AI servers", "puts it all together into A.I. servers"]],
        "cap_head": "The AI chip supply chain in 5 stocks 🔗👇",
        "tags": "#aistocks #semiconductors #stockstowatch #stockmarket #investing",
    },
}


def main():
    name, out = sys.argv[1], sys.argv[2]
    L = LISTS[name]; os.makedirs(out, exist_ok=True)
    rows = L["rows"]
    lines = [[L["hook"], L["sub"], 1.12]]
    lines += [[f"Number {i + 1}, {r[1]}: it {r[3]}.", f"#{i + 1} {r[1]}: {r[2]}", 1.15] for i, r in enumerate(rows)]
    ep = {
        "voice": "am_puck", "header": "THE LIST", "header_right": "AI STOCKS", "loop": True,
        "ticker": ["AI STOCKS", "WHAT THEY DO"] + [r[0] for r in rows] + ["NOT FINANCIAL ADVICE"],
        "scenes": [
            {"type": "list", "title": L["title"], "sub": L["sub"], "rows": [[r[0], r[2]] for r in rows], "lines": lines},
            {"type": "cta", "q": ["WHICH ONE", "WOULD YOU", "ADD?"], "follow": "FOLLOW FOR MORE LISTS", "emoji": ["🤔", "💬", "👇"],
             "lines": [["Which stock would you add to this list? Tell me in the comments.", "Which one would you add? 👇", 1.12],
                       ["Follow for more lists like this.", "Follow for more lists", 1.2]]},
        ],
    }
    cap = [L["cap_head"], "AI stocks explained for beginners: who does what", ""]
    cap += [f"{i + 1}. {r[1]} ({r[0]}): {r[2]}" for i, r in enumerate(rows)]
    cap += ["", "Which stock would YOU add to this list? Drop the ticker 👇",
            "Send this to the friend who keeps asking which AI stocks are which 📲", "",
            "Educational only. Not financial advice, not a buy list.", "", L["tags"]]
    json.dump(ep, open(os.path.join(out, "episode.json"), "w"), indent=1)
    open(os.path.join(out, "caption.txt"), "w").write("\n".join(cap) + "\n")
    print("\n".join(cap))


if __name__ == "__main__":
    main()
