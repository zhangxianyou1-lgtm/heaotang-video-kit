"""Run with python pipeline/test_pipeline.py; no model/network required."""
import copy
import shutil
import tempfile
import uuid
from pathlib import Path
from pipeline import breath_inputs, mapped_words, validate_edit, digest, write


def must_reject(edit, cfg):
    try:
        validate_edit(edit, cfg)
    except ValueError:
        return
    raise AssertionError('Unsafe edit was accepted')


temp = Path(tempfile.gettempdir()) / ('r64-test-' + uuid.uuid4().hex)
temp.mkdir()
try:
    p = Path(temp) / 'source'; p.write_bytes(b'original')
    cfg = {'sources': [str(p)]}
    edit = {'reviewed': True, 'background_reviewed': True, 'review_notes': 'Checked test inputs',
            'sources': [{'file': str(p), 'sha256': digest(p), 'duration': 10,
                         'keep': [[1, 3], [5, 9]], 'notes': 'remove repeated test segment'}]}
    clips = validate_edit(edit, cfg)
    assert sum(c['frames'] for c in clips) == 180
    assert clips[1]['output_start'] == 2 and clips[1]['output_end'] == 6
    for intervals in ([[1, 3], [2, 4]], [[-1, 2]], [[1, 11]], [[1, 1]], [[float('nan'), 2]]):
        bad = copy.deepcopy(edit); bad['sources'][0]['keep'] = intervals; must_reject(bad, cfg)
    bad = copy.deepcopy(edit); bad['reviewed'] = False; must_reject(bad, cfg)
    # Old reviewed inputs remain usable; their keep ranges remove a duplicate take.
    transcript = [{'words': [{'word': text, 'start': a, 'end': b} for text, a, b in
                             [('第一句。', 1.1, 2.8), ('重录。', 3.4, 4.8), ('第三句。', 5.3, 8.9)]]}]
    write(temp / 'source_001.json', transcript)
    edit['breath_options'] = {'emphasis_after': [1]}
    config, tokens = breath_inputs(edit, cfg, temp)
    assert len(tokens) == 2 and config['sentences'][0]['emphasis_after']
    assert [g[0]['word'] for g in tokens] == ['第一句。', '第三句。']
    knots = []
    for index, (a, b, f0, f1) in enumerate([(1.1, 2.8, 1., 52.), (5.3, 8.9, 69., 177.)], 1):
        for edge, seconds, frame in [('start', a, f0), ('end', b, f1)]:
            knots.append(dict(source=str(p), edge=edge, source_sec=seconds, output_frame=frame, sentence=index))
    words = mapped_words(config, tokens, {'speech_knots': knots})
    assert abs(words[1]['start'] - words[0]['end'] - 17/30) < 1e-12
    assert abs(words[1]['end'] - 177/30) < 1e-12
    p.write_bytes(b'replaced'); must_reject(edit, cfg)
finally:
    shutil.rmtree(temp)
print('PASS: legacy reviewed ranges, source integrity, reviewed sentence removal and exact word mapping across extended pauses')
