# asr.py - same as before, returns transcription and also audio duration in seconds

from transformers import WhisperProcessor, WhisperForConditionalGeneration
import torch
import soundfile as sf
import librosa
import tempfile
import os

_MODEL = None
_PROCESSOR = None

def load_model(model_name='tarteel-ai/whisper-base-ar-quran', device=None):
    global _MODEL, _PROCESSOR
    if _MODEL is not None and _PROCESSOR is not None:
        return _MODEL, _PROCESSOR
    if device is None:
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(f'Loading model on {device} (this may take time and download ~1GB+)...')
    _PROCESSOR = WhisperProcessor.from_pretrained(model_name)
    _MODEL = WhisperForConditionalGeneration.from_pretrained(model_name).to(device)
    _MODEL.config.forced_decoder_ids = None
    return _MODEL, _PROCESSOR

def convert_audio_to_whisper_format(input_path, target_sr=16000):
    """
    Convert audio file to the format expected by Whisper (16kHz, mono, WAV)
    Returns path to converted file and original duration
    """
    try:
        # Load audio with librosa (handles resampling automatically)
        audio, sr = librosa.load(input_path, sr=target_sr, mono=True)
        
        # Create temporary file for converted audio
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp_file:
            temp_path = tmp_file.name
        
        # Save as WAV with correct format
        sf.write(temp_path, audio, target_sr, subtype='PCM_16')
        
        # Calculate original duration
        duration = len(audio) / target_sr
        
        return temp_path, duration
        
    except Exception as e:
        print(f"Audio conversion error: {e}")
        # Fallback: try to use original file
        return input_path, 0.0

def transcribe_file(file_path, model_name='tarteel-ai/whisper-base-ar-quran'):
    model, processor = load_model(model_name)
    device = next(model.parameters()).device
    
    # Convert audio to Whisper-compatible format
    converted_path, duration = convert_audio_to_whisper_format(file_path)
    
    try:
        # Load the converted audio
        speech, sr = sf.read(converted_path)
        if len(speech.shape) > 1:
            speech = speech.mean(axis=1)
        
        # Process with Whisper
        inputs = processor(speech, sampling_rate=sr, return_tensors="pt")
        input_features = inputs.input_features.to(device)
        
        with torch.no_grad():
            generated_ids = model.generate(inputs=input_features, max_length=1024)
        
        transcription = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
        
        return transcription, duration
        
    finally:
        # Clean up temporary file if we created one
        if converted_path != file_path and os.path.exists(converted_path):
            try:
                os.remove(converted_path)
            except:
                pass
