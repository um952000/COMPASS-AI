# from .audio import transcribe_to_chunks

# def process_video(source):
#     audio_path = tempfile.mktemp(suffix='.wav')
#     subprocess.run([
#         'ffmpeg', '-i', source.file.path,
#         '-vn', '-acodec', 'pcm_s16le', '-ar', '16000', '-y', audio_path 
#     ],check=True, capture_output=True)
#     return transcribe_to_chunks(audio_path)


# import subprocess, tempfile, os, glob, json
# from .audio import transcribe_to_chunks
# from retrieval.ollama_client import describe_image


# def has_audio_stream(video_path):
#     """Check if the video file has an audio track."""
#     result = subprocess.run([
#         'ffprobe', '-v', 'quiet',
#         '-print_format', 'json',
#         '-show_streams',
#         video_path
#     ], capture_output=True, text=True)
#     data = json.loads(result.stdout)
#     return any(s['codec_type'] == 'audio' for s in data.get('streams', []))


# def extract_keyframes(video_path, every_n_seconds=30):
#     frame_dir = tempfile.mkdtemp()
#     subprocess.run([
#         'ffmpeg', '-i', video_path,
#         '-vf', f'fps=1/{every_n_seconds}',
#         '-vsync', 'vfr',
#         '-q:v', '2',
#         f'{frame_dir}/frame_%04d.png'
#     ], check=True, capture_output=True)

#     frames = []
#     for path in sorted(glob.glob(f'{frame_dir}/frame_*.png')):
#         idx = int(os.path.basename(path).replace('frame_', '').replace('.png', ''))
#         timestamp = (idx - 1) * every_n_seconds
#         with open(path, 'rb') as f:
#             frames.append((timestamp, f.read()))
#         os.remove(path)

#     os.rmdir(frame_dir)
#     return frames


# def process_video(source):
#     chunks = []
#     audio_chunks = []

#     # Step 1 — transcribe audio only if audio stream exists
#     if has_audio_stream(source.file.path):
#         audio_path = tempfile.mktemp(suffix='.wav')
#         subprocess.run([
#             'ffmpeg', '-i', source.file.path,
#             '-vn', '-acodec', 'pcm_s16le', '-ar', '16000', '-y', audio_path
#         ], check=True, capture_output=True)
#         audio_chunks = transcribe_to_chunks(audio_path)
#         for c in audio_chunks:
#             c['content_type'] = 'audio_transcript'
#         chunks.extend(audio_chunks)
#     else:
#         # No audio — log it so you can see it in Celery output
#         import logging
#         logging.getLogger(__name__).info(
#             f"Video {source.title} has no audio stream — skipping transcription"
#         )

#     # Step 2 — extract and describe keyframes (works with or without audio)
#     frames = extract_keyframes(source.file.path, every_n_seconds=30)
#     for timestamp, img_bytes in frames:
#         try:
#             # Use nearest transcript as context if available, otherwise just the title
#             nearest_transcript = ''
#             if audio_chunks:
#                 nearest = min(
#                     audio_chunks,
#                     key=lambda c: abs((c.get('timestamp_start') or 0) - timestamp)
#                 )
#                 nearest_transcript = f"the speaker is saying: '{nearest['text']}'"

#             hint = (
#                 f"{source.title}. At timestamp {timestamp}s"
#                 f"{', ' + nearest_transcript if nearest_transcript else ''}. "
#                 f"Describe what is visible on screen."
#             )
#             description = describe_image(img_bytes, context_hint=hint)
#             chunks.append({
#                 'text': f"[FRAME at {timestamp}s]: {description}",
#                 'timestamp_start': timestamp,
#                 'timestamp_end':   timestamp + 30,
#                 'content_type':    'video_frame',
#             })
#         except Exception as e:
#             chunks.append({
#                 'text': f"[FRAME at {timestamp}s]: could not describe ({e})",
#                 'timestamp_start': timestamp,
#                 'timestamp_end':   timestamp + 30,
#                 'content_type':    'video_frame',
#             })

#     chunks.sort(key=lambda c: c.get('timestamp_start') or 0)
#     return chunks

# ingestion/processors/video.py
import ssl
ssl._create_default_https_context = ssl._create_unverified_context

import subprocess, tempfile, os, glob, json, logging
import easyocr
from .audio import transcribe_to_chunks
from retrieval.ollama_client import describe_image




logger = logging.getLogger(__name__)

# EasyOCR reader — initialise once, reused across all frames
# Downloads model on first run (~200MB), cached after that
_ocr_reader = None

def get_ocr_reader():
    global _ocr_reader
    if _ocr_reader is None:
        _ocr_reader = easyocr.Reader(['en'], gpu=False)
    return _ocr_reader


# ──────────────────────────────────────────────────────────────
# Step 1 helpers — Audio
# ──────────────────────────────────────────────────────────────

def has_audio_stream(video_path):
    result = subprocess.run([
        'ffprobe', '-v', 'quiet',
        '-print_format', 'json',
        '-show_streams', video_path
    ], capture_output=True, text=True)
    data = json.loads(result.stdout)
    return any(s['codec_type'] == 'audio' for s in data.get('streams', []))


# ──────────────────────────────────────────────────────────────
# Step 2 helpers — Video frames (OCR + Vision)
# ──────────────────────────────────────────────────────────────

def extract_frames(video_path, every_n_seconds=15):
    """
    Extract one frame every N seconds.
    Returns list of (timestamp_seconds, image_bytes, image_path).
    """
    frame_dir = tempfile.mkdtemp()
    subprocess.run([
        'ffmpeg', '-i', video_path,
        '-vf', f'fps=1/{every_n_seconds}',
        '-vsync', 'vfr',
        '-q:v', '2',                          # high quality PNG
        f'{frame_dir}/frame_%04d.png'
    ], check=True, capture_output=True)

    frames = []
    for path in sorted(glob.glob(f'{frame_dir}/frame_*.png')):
        idx = int(os.path.basename(path).replace('frame_', '').replace('.png', ''))
        timestamp = (idx - 1) * every_n_seconds
        with open(path, 'rb') as f:
            frames.append((timestamp, f.read(), path))

    return frames, frame_dir


def ocr_frame(image_path):
    """Extract all visible text from a frame using EasyOCR."""
    reader = get_ocr_reader()
    results = reader.readtext(image_path, detail=0)   # detail=0 → text only, no bboxes
    text = ' '.join(results).strip()
    return text


def describe_frame(image_bytes, title, timestamp, transcript_context, ocr_text):
    """
    Ask LLaVA to describe the frame, giving it the transcript and OCR text
    as context so it can produce a richer, more accurate description.
    """
    context_parts = [f"This is frame from a video titled '{title}' at {timestamp}s."]

    if transcript_context:
        context_parts.append(f"The speaker is saying: '{transcript_context}'.")

    if ocr_text:
        context_parts.append(f"Text visible on screen (via OCR): '{ocr_text}'.")

    context_parts.append(
        "Describe what is happening visually. If there are slides, diagrams, "
        "charts, or on-screen text, explain their content in detail. "
        "Combine what the speaker is saying with what is visible."
    )

    return describe_image(image_bytes, context_hint=' '.join(context_parts))


# ──────────────────────────────────────────────────────────────
# Step 3 — Merge transcript + frames by timestamp
# ──────────────────────────────────────────────────────────────

def find_nearest_transcript(audio_chunks, timestamp):
    """Return the transcript chunk whose midpoint is closest to timestamp."""
    if not audio_chunks:
        return ''
    nearest = min(
        audio_chunks,
        key=lambda c: abs(((c.get('timestamp_start') or 0) + (c.get('timestamp_end') or 0)) / 2 - timestamp)
    )
    return nearest['text']


def merge_streams(audio_chunks, frame_data):
    """
    Merge audio transcript chunks and frame analysis into unified entries.

    frame_data: list of dicts with keys:
        timestamp, ocr_text, visual_description

    Strategy:
    - Start with every audio chunk as a base entry
    - For each frame, find the audio chunk whose time range it falls in
      and attach the visual context to it
    - Frames that fall between audio chunks become standalone visual entries
    """
    merged = []

    # Build a lookup: for each audio chunk, collect frames that fall within it
    frame_assignments = {i: [] for i in range(len(audio_chunks))}
    unassigned_frames = []

    for frame in frame_data:
        ts = frame['timestamp']
        assigned = False
        for i, chunk in enumerate(audio_chunks):
            start = chunk.get('timestamp_start') or 0
            end   = chunk.get('timestamp_end') or 0
            if start <= ts <= end:
                frame_assignments[i].append(frame)
                assigned = True
                break
        if not assigned:
            unassigned_frames.append(frame)

    # Build merged entries from audio chunks + their associated frames
    for i, chunk in enumerate(audio_chunks):
        frames = frame_assignments[i]
        visual_parts = []
        ocr_parts    = []

        for f in frames:
            if f['ocr_text']:
                ocr_parts.append(f['ocr_text'])
            if f['visual_description']:
                visual_parts.append(f"[at {f['timestamp']}s] {f['visual_description']}")

        # Build a rich unified text block
        parts = [f"[TRANSCRIPT {chunk['timestamp_start']:.0f}s–{chunk['timestamp_end']:.0f}s]: {chunk['text']}"]
        if ocr_parts:
            parts.append(f"[ON-SCREEN TEXT]: {' | '.join(ocr_parts)}")
        if visual_parts:
            parts.append(f"[VISUAL]: {' '.join(visual_parts)}")

        merged.append({
            'text':            '\n'.join(parts),
            'timestamp_start': chunk['timestamp_start'],
            'timestamp_end':   chunk['timestamp_end'],
            'content_type':    'video_segment',
        })

    # Frames with no matching audio chunk become standalone visual entries
    for frame in unassigned_frames:
        parts = [f"[FRAME at {frame['timestamp']}s]"]
        if frame['ocr_text']:
            parts.append(f"[ON-SCREEN TEXT]: {frame['ocr_text']}")
        if frame['visual_description']:
            parts.append(f"[VISUAL]: {frame['visual_description']}")

        merged.append({
            'text':            '\n'.join(parts),
            'timestamp_start': frame['timestamp'],
            'timestamp_end':   frame['timestamp'] + 15,
            'content_type':    'video_frame',
        })

    return sorted(merged, key=lambda c: c.get('timestamp_start') or 0)


# ──────────────────────────────────────────────────────────────
# Step 4 — Semantic chunking
# ──────────────────────────────────────────────────────────────

def semantic_chunk(merged_entries, max_words=250, overlap_entries=1):
    """
    Group merged entries into chunks that:
    - Don't exceed max_words
    - Respect natural segment boundaries (don't split mid-segment)
    - Overlap by overlap_entries to preserve context across chunk boundaries
    """
    chunks = []
    i = 0

    while i < len(merged_entries):
        window      = []
        word_count  = 0
        start_ts    = merged_entries[i].get('timestamp_start')
        end_ts      = None

        while i < len(merged_entries):
            entry = merged_entries[i]
            entry_words = len(entry['text'].split())

            # If adding this entry would exceed the limit AND we already have
            # something in the window, close this chunk and start a new one
            if word_count + entry_words > max_words and window:
                break

            window.append(entry['text'])
            word_count += entry_words
            end_ts = entry.get('timestamp_end')
            i += 1

        if window:
            chunks.append({
                'text':            '\n\n'.join(window),
                'timestamp_start': start_ts,
                'timestamp_end':   end_ts,
                'content_type':    'video_segment',
            })

            # Step back by overlap_entries so consecutive chunks share context
            i = max(i - overlap_entries, i)

    return chunks


# ──────────────────────────────────────────────────────────────
# Main processor
# ──────────────────────────────────────────────────────────────

def process_video(source):
    logger.info(f"Processing video: {source.title}")

    # ── Step 1: Audio transcription ───────────────────────────
    audio_chunks = []
    if has_audio_stream(source.file.path):
        logger.info("Audio stream found — transcribing")
        audio_path = tempfile.mktemp(suffix='.wav')
        subprocess.run([
            'ffmpeg', '-i', source.file.path,
            '-vn', '-acodec', 'pcm_s16le', '-ar', '16000', '-y', audio_path
        ], check=True, capture_output=True)
        audio_chunks = transcribe_to_chunks(audio_path)
        logger.info(f"Transcription complete — {len(audio_chunks)} segments")
    else:
        logger.info("No audio stream — skipping transcription")

    # ── Step 2: Frame extraction → OCR + Vision ───────────────
    logger.info("Extracting keyframes")
    frames, frame_dir = extract_frames(source.file.path, every_n_seconds=15)
    logger.info(f"Extracted {len(frames)} frames")

    frame_data = []
    for timestamp, img_bytes, img_path in frames:
        try:
            # OCR — extract visible text
            ocr_text = ocr_frame(img_path)
            logger.info(f"  Frame {timestamp}s — OCR: '{ocr_text[:60]}...' " if len(ocr_text) > 60 else f"  Frame {timestamp}s — OCR: '{ocr_text}'")

            # Vision — describe what's happening
            transcript_ctx = find_nearest_transcript(audio_chunks, timestamp)
            visual_desc    = describe_frame(img_bytes, source.title, timestamp, transcript_ctx, ocr_text)
            logger.info(f"  Frame {timestamp}s — Vision: '{visual_desc[:80]}...' " if len(visual_desc) > 80 else f"  Frame {timestamp}s — Vision: '{visual_desc}'")

            frame_data.append({
                'timestamp':          timestamp,
                'ocr_text':           ocr_text,
                'visual_description': visual_desc,
            })
        except Exception as e:
            logger.warning(f"  Frame {timestamp}s failed: {e}")
            frame_data.append({
                'timestamp':          timestamp,
                'ocr_text':           '',
                'visual_description': f'could not process frame ({e})',
            })
        finally:
            # Clean up frame file
            try:
                os.remove(img_path)
            except Exception:
                pass

    try:
        os.rmdir(frame_dir)
    except Exception:
        pass

    # ── Step 3: Merge audio + visual streams ──────────────────
    logger.info("Merging audio and visual streams")

    if audio_chunks and frame_data:
        merged = merge_streams(audio_chunks, frame_data)
    elif audio_chunks:
        # Video had audio but no frames could be extracted
        merged = [{**c, 'content_type': 'audio_transcript'} for c in audio_chunks]
    else:
        # Silent video — frames only
        merged = [{
            'text': '\n'.join(filter(None, [
                f"[FRAME at {f['timestamp']}s]",
                f"[ON-SCREEN TEXT]: {f['ocr_text']}" if f['ocr_text'] else '',
                f"[VISUAL]: {f['visual_description']}",
            ])),
            'timestamp_start': f['timestamp'],
            'timestamp_end':   f['timestamp'] + 15,
            'content_type':    'video_frame',
        } for f in frame_data]

    # ── Step 4: Semantic chunking ─────────────────────────────
    logger.info(f"Semantic chunking {len(merged)} merged entries")
    chunks = semantic_chunk(merged, max_words=250, overlap_entries=1)
    logger.info(f"Final chunk count: {len(chunks)}")

    return chunks