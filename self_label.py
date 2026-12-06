"""Fourth independent annotator: PRISM's own careful read of all 104 headlines.

This is NOT human gold. It is one more AI reading, made independently of the
existing/gemma/qwen labels, so the project can measure the classifier against a
reference that was not used to tune it.

Label rule applied (stated before reading any label file):
  A = a concrete consequence for people beyond the story's subject: a safety or
      disaster warning, an outbreak, a rule/fee/price/benefit that changes for the
      public, a budget or procurement decision, an election result, a regulator or
      court action on a public matter, or a documented scam/contamination pattern
      the public should guard against.
  B = real but bounded: business, sport, culture, foreign affairs, routine agency
      activity, human interest, opinion without new facts.
  C = private-life drama, celebrity, horoscope, entertainment, promotional
      lifestyle content, or engagement bait with no public consequence.

Tie-breaks: a single arrest/accident with no wider pattern -> B; celebrity news ->
C unless it concerns public safety, policy or a court ruling; sports results,
transfers, prize money and awards -> B; corporate PR and product launches -> B;
restaurant, event, merchandise and horoscope items -> C.

Known contamination: 17 headlines were seen earlier in this session alongside
Qwen's tier, so those judgements are not fully blind. They are flagged in
`contaminated` below.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# id -> tier, in baseline-events order. Reasoning is kept for audit, not published.
LABELS = {
    "0af5334b38300ebe0577": ("A", "flood warning; 4 districts told to prepare, dam flag red"),
    "89df7433439f6c763131": ("A", "documents a fake-base-station gambling SMS scam method"),
    "9ffd4063bf03ca945ba3": ("B", "car brand market-entry announcement"),
    "ad3cc5734056a4cdf6d8": ("B", "utility programme news, reads as agency PR"),
    "04a28c81029712dc0bd1": ("B", "export forecast and commentary"),
    "6997b96842c6406a1b71": ("A", "national scheme with eligibility and benefits for the public"),
    "27a94fc75cb2103daab8": ("C", "entertainer clearing up a private matter"),
    "be743dd5b02045ec6396": ("B", "social-security board to meet; no decision yet"),
    "aa9655de00d8ba1e8992": ("B", "single death investigation, no public warning"),
    "c049c82b27691cf9b235": ("C", "horoscope"),
    "4fa19abe3a33d2a96e6e": ("A", "same gambling-SMS scam pattern, public protection"),
    "b498399f12269ebce68e": ("A", "transboundary mine discharge into a Thai river"),
    "966245939aa118320bac": ("A", "subsidy rule change for household solar"),
    "aea48baa15954d4b84f1": ("B", "single speeding incident"),
    "9c4f2369ad9fc0b67c93": ("C", "entertainer's private history"),
    "e8b8f05a0a3dbb4be230": ("A", "10 companies suspected of nominee structuring"),
    "06b191b8898a0bb406b0": ("C", "retail marketing event"),
    "52dd5a4d8ae23e85552a": ("B", "routine MOU signing"),
    "fbbd6b57b98871638814": ("A", "election result reporting; by-election"),
    "38b46f05db7ba407fafa": ("B", "muay thai monthly awards"),
    "46d75b4c3aefa99a5835": ("C", "celebrities suing online critics"),
    "6a2f20e4977b31961b33": ("B", "seminar on small modular reactors"),
    "f543bb0049483bfb3a81": ("A", "30% import tax on online purchases; consumer prices"),
    "da88d6426ce554ae5baa": ("B", "zoo animal naming; human interest"),
    "f0eeaeba9867364cf60a": ("B", "sport delegation send-off"),
    "cb5d350cf62ec1853fc8": ("A", "upstream mine refusal; water contamination risk"),
    "a0e721669c797ed2c61b": ("B", "single illegal-logging enforcement operation"),
    "45ce7d89b32a469a6d85": ("A", "food-safety rumour causing 300m baht damage"),
    "1a9ca2b818850fa2cce2": ("B", "Father's Day human-interest feature"),
    "d38a15bf6c05b9c31a63": ("B", "agency research showcase"),
    "14a354241cb72e0d91e9": ("C", "celebrity brand collaboration"),
    "b87c0d9ceede0c81fe30": ("C", "politician's personal feelings"),
    "08589981acaba2ae2581": ("C", "tabloid private-life dispute"),
    "a1a91a96bc3d75a3788c": ("A", "school bus safety; licence expired 11 years, 40 children"),
    "9a760d6a62648e99c602": ("B", "retail store opening"),
    "72ffd9e63d9f834968b7": ("B", "ministerial forest enforcement"),
    "2e4c638df1082379ebea": ("A", "vehicle trade-in scheme: amounts, eligibility, dates"),
    "35200e1934bd01ec8c03": ("A", "police admitted a wrongful raid; civic accountability"),
    "abf350a6a66235e0dbf3": ("B", "credit-card company targets"),
    "a4bb23d069ed98aeae71": ("A", "influenza outbreak past one million cases; warning"),
    "90e96000708099a40966": ("C", "viral teacher grievance post"),
    "f4441e13fbe2d249ab22": ("C", "temple social-media drama"),
    "4a22d28064adca7a1577": ("B", "protest song and rally call"),
    "3a0ffd467c5ec56008c6": ("B", "opposition criticism of a bill draft"),
    "40be3c7c6f9b36e51b60": ("B", "university attrition figures"),
    "261fa3e3f76cd5b9a986": ("C", "amulet merchandise"),
    "2629df52e1fda1fb0037": ("B", "bail decision in one shooting case"),
    "de2a12172b2b2915beb6": ("B", "political analysis column"),
    "646ea35a111dab43306e": ("A", "claim that mackerel is contaminated by mine toxins"),
    "69cb7402cb0dccb8a706": ("B", "political positioning ahead of a case"),
    "5f0117670bc7b7344568": ("B", "football transfer news"),
    "7144efe38dc3c77d1897": ("C", "astrology/auspicious column"),
    "c6b9dedad5b632ed0a56": ("A", "minimum-wage board failed to agree; affects workers"),
    "a7ed39d1828c6a3c488c": ("A", "call-centre scam method that took 300k from students"),
    "bffcd8de37707c4b1395": ("B", "advocacy statement on pre-trial detention"),
    "18b2754ffce786a85498": ("A", "army procurement dispute; public money accountability"),
    "baf19610b23284ecc5ca": ("B", "EV brand at a motor show"),
    "6846019e50e6f047a91b": ("B", "protest update"),
    "d0748bf677161bad8f13": ("B", "billionaire wealth report"),
    "81df33fe93b5882adc53": ("B", "procedural update on the nominee case"),
    "0b2274d7610408a17d27": ("C", "religious book review"),
    "00de060c7c6c6dea4d32": ("B", "condolence notice for an alumnus"),
    "d548a1508761858a87f5": ("B", "agency reforestation activity"),
    "5052449be96a1f1bc5e7": ("A", "police ordered prosecution over the school-bus case"),
    "32e114d1e2b16b01e351": ("B", "corporate award"),
    "9633360b22a6b343ff97": ("C", "restaurant opening"),
    "d6faaab1aedbee99526e": ("C", "personal honour for an official"),
    "8afb5aa16d76fa34faf6": ("B", "ceremonial alms-giving"),
    "abbd89e4a002f23ee3ec": ("C", "lifestyle sleep listicle"),
    "700457a80cfc641bd400": ("B", "volleyball preview"),
    "186dec75adcf38083e15": ("A", "influenza cases rising again; public health"),
    "54f41442e2c6e1eaa8f7": ("C", "corporate event promotion"),
    "a6b3524f21ebbd26a29c": ("A", "social-security board appointed with immediate effect"),
    "c8e5825c9a43338d55ca": ("B", "university clarification of a statistic"),
    "fdf2c0cc065d25bedd2b": ("A", "three public trade-in schemes explained"),
    "ece5ec8e62b4801f0a6f": ("A", "SEC action against former executives; investor protection"),
    "b669cf1cb41e77b7d43d": ("C", "viral feel-good rescue"),
    "2f886835bdb2e2bcff7f": ("B", "mall development"),
    "da8d71d210bc7a50297e": ("B", "football refereeing dispute"),
    "9fdd6c60f75d69f54d84": ("B", "hunger-strike health update"),
    "9a44ddf373b210a19d62": ("C", "media personality gossip"),
    "80f73ae7f3bd7e4ba6b6": ("B", "hospital introduces a cardiac procedure"),
    "17f95e3318f01516df7c": ("B", "tennis comeback"),
    "f2dd82d326ab3b318488": ("B", "club ticket package"),
    "276bec2f954a1dce1f9a": ("B", "insurer product launch"),
    "f575184ea92d5fc5d3de": ("B", "company anniversary"),
    "b57c94f8aa5edfab4dc8": ("B", "muay thai result"),
    "87d40b7bbb2d88815db7": ("B", "AFC youth qualification format"),
    "cbbc958f219c5c180a67": ("A", "sextortion scam method; immigration arrest"),
    "3b4ed6dd49bbc22d37d4": ("B", "single workplace death"),
    "5af1e90cdb3e592ae973": ("B", "futsal league funding"),
    "e20a6340d8e24bf055f6": ("B", "kickboxing result"),
    "75587c9da099b03a981f": ("B", "counterfeit shirt warehouse raid"),
    "ffcd163cb477d40c7ae3": ("B", "women's league funding"),
    "c9bc366110fa89070d83": ("B", "football team selection"),
    "30850f739c1fe60d2f78": ("B", "kickboxing result"),
    "a89eec75d83d8f0e1cbe": ("B", "football result"),
    "338907be0eecd28a0c36": ("C", "water-filter advertorial"),
    "8872c53f9bb9f2691a72": ("B", "public registration for a ceremonial event"),
    "f79e82cd2dc77e66d03c": ("B", "ministry investment-corridor PR"),
    "fc6e86da2b5f3ab4ed5a": ("A", "cabinet and NSC review a ceasefire deal"),
    "c4f1c7a586523d93eb21": ("B", "hope for border talks; no decision"),
    "ec309fd22d5b640bcf6c": ("B", "embassy information campaign"),
    "6301218c1ae737ae9c2b": ("C", "club merchandise collaboration"),
}

# Headlines surfaced with Qwen's tier earlier in the session, so not blind.
CONTAMINATED = {
    "0af5334b38300ebe0577", "89df7433439f6c763131", "9ffd4063bf03ca945ba3",
    "ad3cc5734056a4cdf6d8", "04a28c81029712dc0bd1", "6997b96842c6406a1b71",
    "27a94fc75cb2103daab8", "be743dd5b02045ec6396", "aa9655de00d8ba1e8992",
    "c049c82b27691cf9b235", "4fa19abe3a33d2a96e6e", "b498399f12269ebce68e",
    "966245939aa118320bac", "aea48baa15954d4b84f1", "9c4f2369ad9fc0b67c93",
    "06b191b8898a0bb406b0", "f2dd82d326ab3b318488",
}


def main():
    events = json.loads((ROOT / "data/baseline-events.json").read_text(encoding="utf-8"))["events"]
    rows, missing = [], []
    for event in events:
        tier, reason = LABELS.get(event["id"], (None, None))
        if tier is None:
            missing.append(event["id"])
        rows.append({"id": event["id"], "title": event["title"], "tier": tier,
                     "reason": reason, "contaminated": event["id"] in CONTAMINATED})
    payload = {
        "note": ("Fourth independent AI annotator, not human gold. Labelled from titles "
                 "only, after the rule above was fixed. Used as an out-of-tuning reference."),
        "annotator": "prism-self-read",
        "n": len(rows),
        "labelled": sum(1 for r in rows if r["tier"]),
        "counts": {t: sum(1 for r in rows if r["tier"] == t) for t in "ABC"},
        "contaminated": sorted(CONTAMINATED),
        "rows": rows,
    }
    path = ROOT / "data" / "labels-self.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: payload[k] for k in ("n", "labelled", "counts")}, ensure_ascii=False))
    if missing:
        print("MISSING", missing)


if __name__ == "__main__":
    main()
