# Setup Instructions

## Prerequisites
- Python 3.8 or higher
- Microphone (for audio recording)
- Internet connection (for API calls and model downloads)

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/YOUR-USERNAME/Quran-Recitation-feedback-generator.git
   cd Quran-Recitation-feedback-generator
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   # On Windows
   venv\Scripts\activate
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   streamlit run app.py
   ```

The app will open in your browser at `http://localhost:8501`

## Features

- 📖 **Surah & Ayah Selection** - Browse all 114 Surahs with their Ayahs
- 🎧 **Reference Audio** - Listen to Alafasy recitation before recording
- 🎤 **Real-time Recording** - Record your recitation directly from your browser
- 📊 **Instant Feedback** - Get detailed analysis of your recitation
- 🎯 **Specific Tips** - Receive personalized improvement suggestions

## First Run

The first time you run the app, it will download the Whisper ASR model (~1GB+). This may take several minutes depending on your internet connection.

## Troubleshooting

**Microphone not working?**
- Ensure your microphone is connected
- Check browser permissions for microphone access
- Try running as administrator

**Model download stuck?**
- Check your internet connection
- Ensure you have enough disk space (~2GB)
- Try again later

**Audio transcription failing?**
- Speak clearly and naturally
- Reduce background noise
- Keep your recitation between 1-30 seconds
