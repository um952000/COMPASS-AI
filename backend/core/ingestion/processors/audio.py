from faster_whisper import WhisperModel

# _model = WhisperModel("base", device="cpu", compute_type="int8")

# def transcribe_to_chunks(audio_path, window_seconds = 45):
#     segments, _ = _model.transcribe(audio_path)
#     chunks, buffer, start = [], [], None
#     for seg in segments:
#         if start is None:
#             start = seg.start
#         buffer.append(seg.text)
#         if seg.end - start >= window_seconds:
#             chunks.append({
#                 'text': ' '.join(buffer).strip(),
#                 'timestamp_start': start,
#                 'timestamp_end': seg.end,
#                 'content_type': 'text',
#             })
#             buffer, start = [], None
#     if buffer:
#         chunks.append({
#             'text': ' '.join(buffer).strip(),
#             'timestamp_start': start,
#             'timestamp_end': seg.end,
#             'content_type': 'text',
#         })
#     return chunks

_model = None

def get_model():
    global _model
    if _model is None:
        _model = WhisperModel(
            "base",
            device="cpu",
            compute_type="int8",
        )
    return _model

def transcribe_to_chunks(audio_path, window_seconds=45):
    print("Creating Whisper model")

    print("Calling transcribe()")

    _model = get_model()

    segments, info = _model.transcribe(audio_path)

    print("Transcribe returned")

    chunks = []
    buffer = []
    start = None

    for seg in segments:
        print(f"Segment: {seg.start:.2f} -> {seg.end:.2f}")

        if start is None:
            start = seg.start

        buffer.append(seg.text)

        if seg.end - start >= window_seconds:
            chunks.append({
                "text": " ".join(buffer).strip(),
                "timestamp_start": start,
                "timestamp_end": seg.end,
                "content_type": "text",
            })
            buffer = []
            start = None

    if buffer:
        chunks.append({
            "text": " ".join(buffer).strip(),
            "timestamp_start": start,
            "timestamp_end": seg.end,
            "content_type": "text",
        })

    print("Returning chunks")

    return chunks


# def process_audio(source):
#     return transcribe_to_chunks(source.file.path)                

def process_audio(source):
    print("=" * 50)
    print("process_audio() called")
    print("Audio:", source.file.path)

    chunks = transcribe_to_chunks(source.file.path)

    print("Transcription completed")
    print("Chunks:", len(chunks))
    print("=" * 50)

    return chunks