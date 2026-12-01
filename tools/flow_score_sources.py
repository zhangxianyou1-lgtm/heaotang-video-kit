"""Acquire Lyria 3 Pro scores and official song stems from the local membership profile."""
from pathlib import Path
import re
import os
import shutil
import subprocess
import tempfile
import zipfile

from flow_audio import INSTRUMENTAL, _duration, loudness
from flow_runtime import (CONNECTOR, connector, job_dir, json_command, ledger, read_plan, remember_request,
                          request_id, require_vault, save_json)
from media_ledger import LISTENING_PENDING, MOOD_TAGS, check_write_guard, compute_sha256, sanitize_segment


MODEL = "Lyria 3 Pro"


def validate_act(act):
    if not isinstance(act,dict) or not isinstance(act.get("id"),str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}",act["id"]):
        raise ValueError("Invalid soundtrack act identifier")
    if not isinstance(act.get("prompt"),str) or not act["prompt"].strip():
        raise ValueError("Supply an instrumental score prompt")
    if act.get("mood",MOOD_TAGS[1]) not in MOOD_TAGS:
        raise ValueError("Unknown music-ledger mood")
    bpm, length, cap = act.get("bpm",88), act.get("length",90), act.get("max_credits")
    if type(bpm) is not int or not 30<=bpm<=300 or type(length) is not int or length<=0:
        raise ValueError("Supply a positive duration in seconds and an integer tempo of 30–300 BPM")
    if cap is not None and (type(cap) is not int or cap<1):
        raise ValueError("Invalid per-song credit cap")


def acquire_track(episode, folder, act):
    validate_act(act)
    require_vault()
    key = act["id"]
    folder=Path(folder).resolve()
    if not folder.is_relative_to(job_dir(episode)) or folder == job_dir(episode):
        raise ValueError("Score output must be inside this episode's job folder")
    source_key=key
    description=act["prompt"]
    changes=folder/"source_revisions.json"
    revision=read_plan(changes).get(key) if changes.exists() else None
    if revision:
        rejected=read_plan(revision["rejected"])
        if rejected["track"]["id"]!=key or rejected["ledger"]["record"]["status"]!="discarded" or rejected["gate"]["passed"]:
            raise ValueError(f"{key} has no rejected source to replace")
        if int(revision["version"])<2 or not revision["prompt"].strip():
            raise ValueError(f"Invalid revision of {key}")
        source_key+=f"-r{int(revision['version'])}"
        description=revision["prompt"]
    root = folder / "sources" / source_key
    rid = request_id(episode, "score-"+folder.relative_to(job_dir(episode)).as_posix()+"-"+source_key+"-pro")
    prompt = description.strip()+" Instrumental acoustic studio performance; no humming or chanting; "+INSTRUMENTAL
    bpm = int(act.get("bpm",88))
    payload = dict(request_id=rid,project=episode,output_dir=str(root),prompt=prompt,format="wav",instrumental=True,
                   model=MODEL,bpm=bpm,length=str(act.get("length",90)))
    if act.get("max_credits") is not None:
        payload["max_total_credits"] = int(act["max_credits"])
    remember_request(root/"request.json",payload)
    result = connector("run-music",payload)
    save_json(root/"receipt.json",result)
    evidence = read_plan(root/("flow-music-"+result["upstream_id"]+".json"))
    if evidence["selected_model"]!=MODEL or evidence["instrumental"] is not True:
        raise ValueError("The live music form did not confirm the specified model and instrumental mode")
    song = evidence["songs"][0]
    wav = Path(song["files"][0]).resolve(strict=True)
    if wav.suffix.lower()!=".wav" or not wav.is_relative_to(root) or str(wav) not in result["files"]:
        raise ValueError("Track WAV and provider receipt disagree")
    mood = act.get("mood",{"act1":MOOD_TAGS[0],"act2":MOOD_TAGS[1],"act3":MOOD_TAGS[0],"act4":MOOD_TAGS[3]}.get(key,MOOD_TAGS[1]))
    lufs, true_peak = loudness(wav)
    duration = _duration(wav)
    saved = ledger("ingest-music","--request-id",rid,"--file",wav,"--project","和奥堂","--mood",mood,
                   "--bpm",bpm,"--vocal-free","true","--loopable","true","--model",MODEL,"--duration",duration,
                   "--lufs",lufs,"--credits",result["credits_spent"],"--prompt",prompt,"--copy-to-vault",
                   "--status","usable","--notes",f"{LISTENING_PENDING}; {episode} {key}; song_id={song['id']}; instrumental enabled in browser")
    if saved["record"]["status"]!="usable":
        raise ValueError("Music ledger marks this track discarded")
    track = dict(id=key,track_id=key,file=str(wav),sha256=saved["record"]["sha256"],model=MODEL,song_id=song["id"],
                 title=song["title"],asset_id=saved["record"]["asset_id"],request_id=rid,upstream_id=result["upstream_id"],
                 before=result["before"],after=result["after"],credits=result["credits_spent"],vault_file=saved["copied_path"],
                 lufs=lufs,true_peak=true_peak,duration_sec=duration,composer_evidence=str(root/("flow-music-"+result["upstream_id"]+".json")),
                 receipt=str(root/"receipt.json"))
    save_json(root/"track.json",track)
    return track


def archive_file(source, target, checksum):
    target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():
        check_write_guard(source.stat().st_size,target,is_cloud_vault=True)
        with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as f:
            temp=Path(f.name)
        try:
            shutil.copyfile(source,temp)
            if compute_sha256(temp)!=checksum:
                raise ValueError(f"Archive hash mismatch for {source}")
            os.replace(temp,target)
        finally:
            temp.unlink(missing_ok=True)
    if compute_sha256(target)!=checksum:
        raise ValueError(f"Existing archived file differs: {target}")


def get_stems(folder, track):
    """Use Get stems on the exact song UUID; retain its native export and verified local WAVs."""
    paths = require_vault()
    folder = Path(folder).resolve()
    master = Path(track["file"]).resolve(strict=True)
    if not master.is_relative_to(folder / "sources"):
        raise ValueError("The official source must be inside the current soundtrack folder")
    root = master.parent / "stems"
    destination = (Path(track["vault_file"]).parent / (track["asset_id"] + "_stems")).resolve()
    if not destination.is_relative_to(paths["music_pool_dir"].resolve()):
        raise ValueError("Wrong stem archive destination")
    check_write_guard(0, destination, is_cloud_vault=True)
    rid=request_id(track["request_id"],"get-stems")
    payload=dict(request_id=rid,song_id=track["song_id"],output_dir=str(root))
    remember_request(root/"request.json",payload)
    result=json_command(["node",CONNECTOR,"music-stems","-"],payload)
    if (result["phase"]!="done" or result["upstream_id"]!=track["song_id"] or result["kind"]!="music"
            or result["id"]!=rid or result["credits_spent"]!=result["before"]-result["after"] or result["credits_spent"]<0):
        raise ValueError(f"Get stems for {track['song_id']} requires reconciliation")
    save_json(root/"receipt.json",result)
    package,=[Path(p).resolve(strict=True) for p in result["files"]]
    if not package.is_relative_to(root) or not zipfile.is_zipfile(package):
        raise ValueError("Official stem export is not a ZIP in its requested directory")
    sha=compute_sha256(package)
    archived=destination/package.name
    archive_file(package,archived,sha)
    out=[]
    with zipfile.ZipFile(package) as z:
        for item in z.infolist():
            filename=Path(item.filename.replace("\\","/"))
            if item.is_dir() or filename.suffix.lower() not in {".wav",".flac",".mp3",".aac",".m4a",".ogg",".aif",".aiff"} or any(p.startswith(".") or p=="__MACOSX" for p in filename.parts):
                continue
            role=filename.stem
            local=root/f"{len(out)+1:02d}-{sanitize_segment(role,'stem')}{filename.suffix.lower()}"
            with z.open(item) as src, tempfile.NamedTemporaryFile(dir=root,delete=False) as f:
                tmp=Path(f.name)
                shutil.copyfileobj(src,f)
            try:
                if local.exists() and compute_sha256(tmp)!=compute_sha256(local):
                    raise ValueError(f"Conflicting native stem: {local}")
                os.replace(tmp,local)
            finally:
                tmp.unlink(missing_ok=True)
            duration=_duration(local)
            wav=local
            if local.suffix.lower()!=".wav":
                wav=local.with_suffix(".decoded.wav")
                subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(local),"-vn","-ar","48000","-c:a","pcm_s24le",str(wav)],check=True)
            stemsha=compute_sha256(wav)
            out.append(dict(file=str(wav),sha256=stemsha,role=role,id=track["id"],track_id=track["id"],song_id=track["song_id"],
                            parent_asset_id=track["asset_id"],model=MODEL,source="Flow Music Get stems",
                            native_member=item.filename,native_file=str(local),native_sha256=compute_sha256(local),
                            archive=str(package),archive_sha256=sha,vault_archive=str(archived),duration_sec=duration,
                            request_id=rid,upstream_id=result["upstream_id"],before=result["before"],after=result["after"]))
    if not out:
        raise ValueError("Official stem export contains no audio tracks")
    manifest=root/"stems.json"
    save_json(manifest,{"track":track,"zip_sha256":sha,"export_receipt":result,"stems":out})
    archive_file(manifest,destination/"stems.json",compute_sha256(manifest))
    return out


def screen_track(track):
    from flow_soundtrack_qa import scan_instrumentals
    root=Path(track["file"]).parent
    proof=root/"voice_gate.json"
    try:
        scan_instrumentals([track["file"]],proof)
    except ValueError:
        if not proof.is_file():
            raise
        evidence=read_plan(proof)["tracks"]
        if len(evidence)!=1 or evidence[0]["sha256"]!=track["sha256"] or not evidence[0]["flagged_windows"]:
            raise
        note="YAMNet flagged vocal activity on full master: "+str(evidence[0]["flagged_windows"][:4])
        result=ledger("review-music","--asset-id",track["asset_id"],"--verdict","discarded","--note",note)
        save_json(root/"rejection.json",dict(track=track,ledger=result,gate=evidence[0],reason=note))
        return False
    return True


def accepted_track(episode,folder,act):
    revisions=folder/"source_revisions.json"
    rejected=folder/"sources"/act["id"]/"rejection.json"
    for _ in range(2):
        changes=read_plan(revisions) if revisions.is_file() else {}
        if rejected.is_file() and act["id"] not in changes:
            # A reconciled, machine-rejected first rendition may receive one new music request.
            # A missing track/receipt or an unconfirmed debit never reaches this path.
            changes[act["id"]]=dict(version=2,rejected=str(rejected),prompt=act["prompt"]+
                " Begin immediately with instruments. No count-in, voice tags, speech, choir or sung or hummed intro, anywhere.")
            save_json(revisions,changes)
        track=acquire_track(episode,folder,act)
        if screen_track(track):
            return track
        if act["id"] in changes:
            break
    raise ValueError(f"{act['id']}: replacement exceeded the vocal threshold; reconciled takes are in the music ledger")


def ensure_sources(episode, folder, acts):
    folder=Path(folder).resolve()
    acts=list(acts)
    for act in acts:
        validate_act(act)
    if len(acts)<1 or len({a["id"] for a in acts})!=len(acts):
        raise ValueError("Supply unique act identifiers")
    require_vault()
    tracks=[]
    for act in acts:
        track=accepted_track(episode,folder,act)
        tracks.append(track)
        save_json(folder/"sources.partial.json",{"tracks":tracks,"stems":[]})
    from flow_soundtrack import stem_slices
    requested=[t for t,a in zip(tracks,acts) if a.get("get_stems")]
    candidates=requested+[t for key in ("act3","act2") for t in tracks if t["id"]==key]
    if not candidates:
        candidates=[tracks[0]]
    stems=[]
    missing={"low","click","swell"}
    def add_export(track):
        bundle=get_stems(folder,track)
        for kind in sorted(missing):
            try:
                stem_slices(bundle,{kind})
            except ValueError as e:
                if not str(e).startswith("No suitable organic "):
                    raise
            else:
                missing.remove(kind)
        stems.extend(bundle)
    for track in {t["id"]:t for t in candidates}.values():
        add_export(track)
        if not missing:
            break
    if missing:
        palette=accepted_track(episode,folder,dict(id="hitpalette",bpm=72,length=60,prompt=
            "Dry acoustic drum kit studio sampling session, isolated drum hits separated by long silent spaces. "
            "Soft felt kick, mellow cross-stick on a wooden rim, gentle brushed snare taps, feather-light brushed cymbal swishes. "
            "A few round upright bass plucks. Start with a single actual drum hit. No bells, beeps, melodic accompaniment, count-in or human sounds."))
        tracks.append(palette)
        add_export(palette)
    if missing:
        raise ValueError("Official exports lack suitable source attacks for "+", ".join(sorted(missing)))
    changes=folder/"source_revisions.json"
    rejected=[read_plan(v["rejected"]) for v in read_plan(changes).values()] if changes.exists() else []
    book={"tracks":tracks,"stems":stems,"discarded":rejected}
    save_json(folder/"sources.json",book)
    return book


def self_check():
    from unittest.mock import patch
    import sys
    from unittest import TestCase

    subject = sys.modules[__name__]
    checks = TestCase()
    first = {"id": "act1", "prompt": "Warm acoustic bass"}
    invalid = {"id": "act2", "prompt": "Soft brushes", "mood": "unknown"}
    with tempfile.TemporaryDirectory() as tmp, patch.object(subject, "connector") as paid:
        folder = Path(tmp)
        with patch.object(subject, "require_vault") as vault:
            with checks.assertRaisesRegex(ValueError, "Unknown music-ledger mood"):
                ensure_sources("test", folder, [first, invalid])
            vault.assert_not_called()
        with patch.object(subject, "require_vault", side_effect=ValueError("offline")):
            with checks.assertRaisesRegex(ValueError, "offline"):
                ensure_sources("test", folder, [first])
            with patch.object(subject, "json_command") as export:
                with checks.assertRaisesRegex(ValueError, "offline"):
                    get_stems(folder, {})
                export.assert_not_called()
        paid.assert_not_called()

        def acquire(_episode, job_folder, act):
            revisions = job_folder / "source_revisions.json"
            version = read_plan(revisions)[act["id"]]["version"] if revisions.exists() else 1
            return {"id": act["id"], "version": version}

        def screen(track):
            if track["version"] == 1:
                save_json(folder / "sources" / track["id"] / "rejection.json", {"track": track})
                return False
            return True

        with patch.object(subject, "acquire_track", side_effect=acquire), patch.object(subject, "screen_track", side_effect=screen):
            checks.assertEqual(accepted_track("test", folder, first)["version"], 2)
            checks.assertEqual(accepted_track("test", folder, first)["version"], 2)
            changes = read_plan(folder / "source_revisions.json")
            checks.assertEqual(changes[first["id"]]["version"], 2)
    print("PASS: track/stem preflight, silent failure before submission, and resume after a rejected first take")


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-check",action="store_true",required=True)
    if parser.parse_args().self_check:
        self_check()
