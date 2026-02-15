# quran_api.py - simple helper using alquran.cloud (no auth)
import requests

BASE = 'https://api.alquran.cloud/v1/ayah/{surah}:{ayah}/quran-uthmani'  # returns Arabic Uthmani text
SURAH_BASE = 'https://api.alquran.cloud/v1/surah'
AUDIO_BASE = 'https://api.alquran.cloud/v1/ayah/{surah}:{ayah}/ar.alafasy'  # Reference audio

def fetch_ayah(surah, ayah):
    url = BASE.format(surah=surah, ayah=ayah)
    r = requests.get(url, timeout=10)
    if r.status_code != 200:
        raise Exception(f'API error {r.status_code} - {r.text}')
    data = r.json()
    # structure: { "data": { "text": "..." } }
    text = data.get('data', {}).get('text', '')
    return text

def fetch_ayah_audio(surah, ayah):
    """Fetch reference audio for an Ayah (Alafasy recitation)"""
    try:
        url = AUDIO_BASE.format(surah=surah, ayah=ayah)
        r = requests.get(url, timeout=10)
        if r.status_code != 200:
            return None
        data = r.json()
        audio_url = data.get('data', {}).get('audio', '')
        return audio_url
    except Exception as e:
        print(f"Error fetching audio: {e}")
        return None

def fetch_surahs():
    """Fetch list of all Surahs with their names and number of Ayahs"""
    try:
        url = SURAH_BASE
        r = requests.get(url, timeout=10)
        if r.status_code != 200:
            raise Exception(f'API error {r.status_code}')
        data = r.json()
        surahs = data.get('data', [])
        # Return a list of tuples: (surah_number, surah_name, ayah_count)
        return [(s['number'], s['name'], s['numberOfAyahs']) for s in surahs]
    except Exception as e:
        print(f"Error fetching surahs: {e}")
        return []
