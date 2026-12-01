"""Build the 30 fps music cue sheet from an episode plan and real word timings."""
from math import ceil, isfinite

FPS = 30
RATE = 48000
SAMPLES_PER_FRAME = RATE // FPS
STYLES = (
    ("Restrained opening with felt piano, warm upright bass pizzicato and an intimate room.", 76),
    ("Bright, practical narrative pulse, warm wooden marimba, mellow electric piano and brushed snare.", 92),
    ("Measured tension, muted staccato chamber strings, woody rim taps and a steady low pulse.", 96),
    ("Confident, gentle resolution with fingerpicked acoustic guitar, upright piano and soft string support.", 84),
)


def word_spans(timing, total_samples):
    if isinstance(timing, list):
        rows = timing
    elif "words" in timing:
        rows = timing["words"]
    else:
        rows = [w for s in timing.get("segments", []) for w in s.get("words", [])]
    if not rows:
        raise ValueError("Supply word timings as words[] or segments[].words[] with start/end seconds.")
    result = []
    for row in rows:
        a, b = float(row["start"]), float(row["end"])
        if not isfinite(a) or not isfinite(b):
            raise ValueError("Non-finite word timing")
        s, e = round(a * RATE), round(b * RATE)
        token = row.get("word", row.get("text", "")).strip()
        if not token or not 0 <= s < e <= total_samples or (result and s < result[-1][0]):
            raise ValueError(f"Invalid or unordered word timing: {row!r}")
        result.append((s, e, token))
    return result


def build(plan, timing):
    """Explicit soundtrack cues override automatic defaults. All intervals are half-open."""
    spec = plan.get("soundtrack", plan)
    fps = plan.get("fps", FPS)
    count = plan["total_frames"]
    if fps != FPS or type(count) is not int or count <= 0:
        raise ValueError("Expected a positive total_frames count at 30 fps.")
    words = word_spans(timing, count * SAMPLES_PER_FRAME)
    slots = plan.get("slots", [])
    packages = spec.get("packaging")
    if packages is None:
        packages = [{"start_frame":s["start_frame"], "end_frame":s["end_frame"],
                     "file":s.get("audio_file") or s.get("packaging_audio")}
                    for s in slots if s.get("mode") == "B" and s.get("has_audio", True)]
    packages = sorted(packages, key=lambda p: p["start_frame"])
    previous = 0
    body = []
    for p in packages:
        a, b = p["start_frame"], p["end_frame"]
        if not p.get("file") or not (previous <= a < b <= count):
            raise ValueError("Each B interval needs a packaging WAV and nonoverlapping frame bounds.")
        if a > previous:
            body.append((previous, a))
        previous = b
    if previous < count:
        body.append((previous, count))
    if not body:
        raise ValueError("The plan has no narrative frames outside packaging.")

    pauses = []
    sentences = [0]
    last_end, last_text = words[0][1], words[0][2]
    for s, e, token in words[1:]:
        if s-last_end >= RATE//5 or last_text.endswith(("。","！","？","?","!",".")):
            sentences.append(round(s / SAMPLES_PER_FRAME))
        for a, b in body:
            lo, hi = max(last_end, a*SAMPLES_PER_FRAME), min(s, b*SAMPLES_PER_FRAME)
            if hi-lo >= round(.4*RATE):
                pauses.append({"start_sample":lo, "end_sample":hi})
        last_end, last_text = max(last_end,e), token
    def in_body(frame):
        return any(a <= frame < b for a,b in body)

    acts = spec.get("acts")
    if acts is None:
        a0, end = body[0][0], body[-1][1]
        candidates = sorted({*sentences, *(s["start_frame"] for s in slots)} - {a0})
        starts = [a0]
        for prop in (.23,.51,.76):
            options = [f for f in candidates if starts[-1] + 4*FPS <= f <= end - 4*FPS and in_body(f)]
            if options:
                starts.append(min(options, key=lambda f: abs(f - (a0+(end-a0)*prop))))
        acts = []
        for i, (a,b) in enumerate(zip(starts, starts[1:]+[end])):
            phrase, bpm = STYLES[i if len(starts)==4 else round(i*3/max(1,len(starts)-1))]
            scene = next((str(s.get("quote",""))[:70] for s in slots if s["start_frame"]<=a<s["end_frame"]), "")
            prompt = f"Instrumental documentary underscore. {phrase} No vocals, no singing, speech-friendly midrange, no bells, seamless loop."
            if scene:
                prompt += f" Visual context only; leave room for the narrator: {scene}"
            acts.append(dict(id=f"act{i+1}",start_frame=a,end_frame=b,prompt=prompt,bpm=bpm,
                             length=max(30,ceil((b-a)/FPS)+3)))
    if not acts or len({act["id"] for act in acts}) != len(acts):
        raise ValueError("Each act needs a distinct ID.")
    for i, act in enumerate(acts):
        a, b = act["start_frame"], act["end_frame"]
        if not (0 <= a < b <= count and act.get("prompt")) or (i and a != acts[i-1]["end_frame"]):
            raise ValueError("Acts must be ordered and contiguous, with a prompt and valid bounds.")
    if acts[0]["start_frame"] > body[0][0] or acts[-1]["end_frame"] < body[-1][1]:
        raise ValueError("The act plan does not cover every narrative frame.")

    hits = spec.get("hits")
    if hits is None:
        by_frame = {act["start_frame"]:dict(frame=act["start_frame"],type="swell",anchor_basis="act boundary") for act in acts[1:]}
        decisions = plan.get("sfx_events", [])
        decided_slots = {(row.get("task_id"), row.get("slot_start")) for row in decisions}
        for s in slots:
            if s.get("mode") in ("A","D","R") and (s["task_id"],s["start_frame"]) not in decided_slots:
                f = s["start_frame"]
                by_frame.setdefault(f, dict(frame=f,type="click",label=s["task_id"],anchor_basis="picture cut"))
        for event in plan.get("visual_events", []):
            f = event["global_frame"]
            by_frame[f] = dict(frame=f,type=event.get("type","click"),label=event.get("visual_event",""),anchor_basis="visual event")
        for cue in decisions:
            if cue.get("alignment_status") == "aligned":
                f = cue["global_frame"]
                by_frame[f] = dict(frame=f,type="low",label=cue.get("anchor",""),anchor_basis="approved frame")
        hits = [h for f,h in sorted(by_frame.items()) if in_body(f)]
    drops = spec.get("drops")
    if drops is None:
        drops = []
        for a,b in [(act["start_frame"],act["end_frame"]) for act in acts[-2:]]:
            breaths = [p for p in pauses if a*SAMPLES_PER_FRAME <= p["start_sample"] and p["end_sample"] <= b*SAMPLES_PER_FRAME]
            if breaths:
                end = breaths[-1]["end_sample"] // SAMPLES_PER_FRAME
                drops.append(dict(start_frame=end-12,end_frame=end,depth_db=-18))
    for cue in hits:
        if type(cue["frame"]) is not int or cue["type"] not in ("low","click","swell") or not in_body(cue["frame"]):
            raise ValueError(f"Invalid hit point: {cue}")
    if len({h["frame"] for h in hits}) != len(hits):
        raise ValueError("Duplicate hit on the same frame.")
    for d in drops:
        if not any(a<=d["start_frame"]<d["end_frame"]<=b for a,b in body):
            raise ValueError(f"Drop crosses a packaging or episode boundary: {d}")
    return {**spec, "total_frames":count,"fps":fps,"acts":acts, "hits":hits,
            "drops":drops,"packaging":packages,"pauses":pauses}


def self_check():
    words = [{"start":i,"end":i+.5,"word":"句。"} for i in range(23)]
    plan = {"total_frames":690,"slots":[{"mode":"A","start_frame":60,"end_frame":75,"task_id":"A01"}]}
    score = build(plan,{"segments":[{"words":words}]})
    assert len(score["acts"]) == 4 and len(score["pauses"]) == 22
    assert any(c["frame"] == 60 and c["type"] == "click" for c in score["hits"])
    assert build(score, words)["drops"] == score["drops"]
    silent_brand = dict(mode="B", start_frame=300, end_frame=330, has_audio=False)
    with_visual_brand = build({**plan, "slots":[*plan["slots"], silent_brand]}, words)
    assert not with_visual_brand["packaging"] and with_visual_brand["pauses"] == score["pauses"]
    cue = dict(task_id="A01",slot_start=60,slot_end=75,anchor="句",alignment_status="not_used",reason="导演不用")
    decisions = {**plan,"sfx_events":[cue]}
    assert all(c["frame"] != 60 for c in build(decisions,words)["hits"])
    cue["alignment_status"] = "pending_word_alignment"
    assert all(c["frame"] != 60 for c in build(decisions,words)["hits"])
    decisions["visual_events"] = [dict(global_frame=60,visual_event="单独签收的动作")]
    assert next(c for c in build(decisions,words)["hits"] if c["frame"]==60)["anchor_basis"] == "visual event"
    cue.update(alignment_status="aligned",global_frame=68)
    assert next(c for c in build(decisions,words)["hits"] if c["frame"]==68)["anchor_basis"] == "approved frame"
    try:
        build({**plan,"soundtrack":{"hits":[{"frame":691,"type":"click"}]}},words)
    except ValueError:
        pass
    else:
        raise AssertionError("Accepted out-of-range hit")
    return True


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-check",action="store_true",required=True)
    parser.parse_args()
    self_check()
    print("PASS: flow_score_plan")
