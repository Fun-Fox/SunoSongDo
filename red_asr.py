from FireRedASR.fireredasr.models.fireredasr import FireRedAsr

batch_uttid = ["BAC009S0764W0121"]
batch_wav_path = [r"C:\Users\admin\PycharmProjects\SunoSongDo\FireRedASR\examples\wav\BAC009S0764W0121.wav"]

# FireRedASR-AED

# FireRedASR-LLM
model = FireRedAsr.from_pretrained("llm", "FireRedASR/pretrained_models/FireRedASR-LLM-L")
results = model.transcribe(
    batch_uttid,
    batch_wav_path,
    {
        "use_gpu": 1,
        "beam_size": 3,
        "decode_max_len": 0,
        "decode_min_len": 0,
        "repetition_penalty": 3.0,
        "llm_length_penalty": 1.0,
        "temperature": 1.0
    }
)

print(results)