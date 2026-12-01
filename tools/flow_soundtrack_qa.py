"""Offline YAMNet vocal-activity gate for unaccompanied Flow Music masters."""
import argparse
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import numpy as np

from flow_runtime import CONNECTOR, read_plan, save_json
from media_ledger import compute_sha256

MODEL_HASH = "4d8b4a53282dc83ef04e3e7dbc4fbc98082e34e44ed798e16c3a0cdd4c584faf"
THRESHOLD = 0.30
HOP = 7800
# Speech, shouting, whispering, laughter, singing, chanting, rap and humming.
VOICE_CLASSES = list(range(0, 23)) + list(range(24, 33))


def load_model(path=None):
    cache = CONNECTOR.parent / "audio-qa"
    path = Path(path or os.environ.get("FLOW_YAMNET_MODEL") or cache / "yamnet.tflite")
    content = path.read_bytes() if path.is_file() else b""
    if hashlib.sha256(content).hexdigest() != MODEL_HASH:
        raise ValueError(f"Missing or unrecognized Google MediaPipe YAMNet float32/v1 model at {path}; set FLOW_YAMNET_MODEL")
    runtime = Path(os.environ.get("FLOW_LITERT_PYTHON") or cache / "python")
    if runtime.is_dir() and str(runtime) not in sys.path:
        sys.path.append(str(runtime))
    from ai_edge_litert.interpreter import Interpreter
    # LiteRT on Windows cannot open some Unicode filenames through its native file loader.
    model = Interpreter(model_content=content,num_threads=2)
    model.allocate_tensors()
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        labels = archive.read("yamnet_label_list.txt").decode().splitlines()
    return model, labels


def self_check(model_path=None):
    model, labels = load_model(model_path)
    inp = model.get_input_details()[0]
    model.set_tensor(inp["index"], np.zeros(inp["shape"], dtype=inp["dtype"]))
    model.invoke()
    scores = model.get_tensor(model.get_output_details()[0]["index"])[0]
    if (scores.shape != (len(labels),) or labels[int(scores.argmax())] != "Silence"
            or not np.isfinite(scores).all() or scores[VOICE_CLASSES].max() >= THRESHOLD):
        raise ValueError("YAMNet failed to identify its silent input")


def score_track(model, labels, path):
    args = ["ffmpeg","-nostdin","-v","error","-i",str(path),"-map","0:a:0","-ac","1","-ar","16000","-f","f32le","-"]
    samples = np.frombuffer(subprocess.check_output(args),dtype="<f4")
    if not len(samples) or not np.isfinite(samples).all() or np.max(np.abs(samples)) < 1e-5:
        raise ValueError(f"Empty or silent audio: {path}")
    inp, out = model.get_input_details()[0], model.get_output_details()[0]["index"]
    length = int(inp["shape"][0])
    scores = []
    for i in range(0,len(samples),HOP):
        clip = samples[i:i+length]
        model.set_tensor(inp["index"],np.pad(clip,(0,length-len(clip))))
        model.invoke()
        scores.append(model.get_tensor(out)[0,VOICE_CLASSES])
    scores = np.asarray(scores)
    hot = np.flatnonzero(scores.max(axis=1) >= THRESHOLD)
    return {"samples_at_16k":len(samples),"window_samples":length,"windows":len(scores),
            "peak_by_class":{labels[idx]:round(float(peak),6) for idx,peak in zip(VOICE_CLASSES,scores.max(axis=0))},
            "flagged_windows":[{"time_sec":round(int(i)*HOP/16000,4),
                                "label":labels[VOICE_CLASSES[int(scores[i].argmax())]],
                                "score":round(float(scores[i].max()),6)} for i in hot],
            "passed":len(hot)==0}


def scan_instrumentals(paths, output, *, model_path=None):
    files = list(dict.fromkeys(Path(p).resolve(strict=True) for p in paths))
    if not files:
        raise ValueError("At least one unaccompanied master is required")
    model, labels = load_model(model_path)
    settings = {"model_sha256":MODEL_HASH,"sample_rate":16000,"hop_samples":HOP,
                "threshold":THRESHOLD,"classes":[labels[i] for i in VOICE_CLASSES]}
    output = Path(output)
    old = read_plan(output) if output.is_file() else {}
    cached = {r["sha256"]:r for r in old.get("tracks",[]) if old.get("settings")==settings}
    results = []
    for path in files:
        digest = compute_sha256(path)
        previous = cached.get(digest)
        result = previous if previous is not None else score_track(model,labels,path)
        results.append({**result,"file":str(path),"sha256":digest})
    report = {"settings":settings,"tracks":results,"passed":all(r["passed"] for r in results)}
    save_json(output,report)
    if not report["passed"]:
        raise ValueError(f"YAMNet flagged possible voice; inspect times and labels in {output}")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("masters",type=Path,nargs="*")
    parser.add_argument("--output",type=Path)
    parser.add_argument("--self-check",action="store_true",help="Verify model SHA and run local LiteRT inference")
    parser.add_argument("--model",type=Path)
    args = parser.parse_args()
    if args.self_check:
        if args.masters or args.output:
            parser.error("Use --self-check alone or with --model")
        self_check(args.model)
        print(f"PASS: YAMNet model {MODEL_HASH}, local inference classified silence")
    elif args.masters and args.output:
        scan_instrumentals(args.masters,args.output,model_path=args.model)
    else:
        parser.error("Provide masters and --output, or --self-check")
