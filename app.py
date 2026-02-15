# app.py - Streamlit app with verse lookup, improved matching, per-word playback
import streamlit as st
import tempfile, os, math, html
from asr import transcribe_file
from utils import word_diff_score, audio_file_to_data_uri, clean_text_ar, analyze_mistakes_and_provide_feedback
from quran_api import fetch_ayah, fetch_surahs, fetch_ayah_audio
import librosa, soundfile as sf, base64
import numpy as np

# Try to import sounddevice for audio recording
try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except (OSError, ImportError) as e:
    sd = None
    SOUNDDEVICE_AVAILABLE = False

st.set_page_config(page_title='Quran Recitation Feedback', layout='wide', initial_sidebar_state='collapsed')

# Apply custom theme colors - White and Green only
st.markdown("""
    <style>
    :root {
        --primary-color: #1d4f31;
        --text-color: #ffffff;
        --bg-color: #ffffff;
    }
    
    .main {
        background-color: #ffffff;
    }
    
    body {
        background-color: #ffffff;
    }
    
    .stButton button {
        background-color: #1d4f31;
        color: #ffffff;
        border: none;
        font-weight: bold;
    }
    
    .stButton button:hover {
        background-color: #2a6b41;
        color: #ffffff;
    }
    
    .stSelectbox, .stNumberInput {
        background-color: #ffffff;
    }
    
    .stTextArea textarea {
        background-color: #ffffff;
        color: #1d4f31;
        border: 1px solid #1d4f31;
    }
    
    h1, h2, h3 {
        color: #1d4f31;
    }
    
    p, span, div {
        color: #1d4f31;
    }
    
    .stSuccess {
        background-color: #e8f5e9;
        color: #1d4f31;
        border-left: 4px solid #1d4f31;
    }
    
    .stInfo {
        background-color: #e8f5e9;
        color: #1d4f31;
        border-left: 4px solid #2a6b41;
    }
    
    .stWarning {
        background-color: #f1f8e9;
        color: #1d4f31;
        border-left: 4px solid #4caf50;
    }
    
    .stError {
        background-color: #e8f5e9;
        color: #1d4f31;
        border-left: 4px solid #1d4f31;
    }
    
    .stProgress > div > div > div {
        background-color: #1d4f31;
    }
    
    .stProgress > div > div {
        background-color: #e8f5e9;
    }
    </style>
""", unsafe_allow_html=True)

# Fetch surahs and create display names with caching
@st.cache_data
def get_surah_list():
    return fetch_surahs()

st.title('🕌 Quran Recitation Feedback')
st.write('_Master your Quranic recitation with AI-powered feedback_')

# Show warning if sounddevice is not available
if not SOUNDDEVICE_AVAILABLE:
    st.warning('⚠️ **Audio recording feature is disabled.** To enable it, install PyAudio: `pip install pyaudio`')

# Add progress indicator
progress_steps = ["📖 Select Verse", "🎧 Listen", "🎤 Record", "📊 Review"]
current_step = 0

if st.session_state.get('fetched_verse'):
    current_step = 1
if st.session_state.get('audio_data'):
    current_step = 2

st.divider()

# Create tabs for better organization
tab1, tab2, tab3 = st.tabs(["📖 Select & Listen", "🎤 Record", "📊 Results"])

with tab1:
    col_select, col_audio = st.columns([1, 1])
    
    with col_select:
        st.subheader("📍 Choose Your Verse")
        st.caption("Select Surah and Ayah to begin")

        st.markdown("**Select Surah:**")
        surahs = get_surah_list()
        if surahs:
            # Create dropdown with Surah names
            surah_options = [f"{s[0]}. {s[1]} ({s[2]} Ayahs)" for s in surahs]
            selected_surah = st.selectbox('', surah_options, key='surah_select', label_visibility='collapsed')
            selected_surah_num = int(selected_surah.split('.')[0])
            selected_surah_ayah_count = [s[2] for s in surahs if s[0] == selected_surah_num][0]
            
            # Ayah dropdown based on selected surah
            st.markdown("**Select Ayah:**")
            ayah_options = list(range(1, selected_surah_ayah_count + 1))
            ayah = st.selectbox('', ayah_options, key='ayah_select', label_visibility='collapsed')
            surah = selected_surah_num
            
            # Automatically fetch verse and audio when selection changes
            try:
                verse_text = fetch_ayah(surah, ayah)
                st.session_state['fetched_verse'] = verse_text
                
                # Also fetch reference audio
                audio_url = fetch_ayah_audio(surah, ayah)
                if audio_url:
                    st.session_state['reference_audio'] = audio_url
            except Exception as e:
                st.error('Failed to fetch verse: ' + str(e))
                st.session_state['fetched_verse'] = ''
                st.session_state['reference_audio'] = None
        else:
            st.error("Could not fetch Surahs list. Please try again later.")
            surah = st.number_input('Surah (1-114)', min_value=1, max_value=114, value=1, step=1)
            ayah = st.number_input('Ayah', min_value=1, value=1, step=1)

    with col_audio:
        st.subheader("🎧 Reference Audio")
        if st.session_state.get('reference_audio'):
            st.success("✅ Audio Ready!")
            st.audio(st.session_state['reference_audio'], format='audio/mp3')
            st.caption("Listen to the Alafasy recitation")
        else:
            st.info("👆 Select a verse to load reference audio")

    st.subheader('🎤 Record Your Recitation')
    st.caption('Click the button below to start recording. Speak clearly and naturally.')

    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button('🔴 Start Recording', use_container_width=True, key='start_rec'):
            st.session_state['recording'] = True
            st.session_state['audio_data'] = []
            st.info('🎙️ Recording started... Click "Stop Recording" when done.')

    with col2:
        if st.button('⏹️ Stop Recording', use_container_width=True, key='stop_rec'):
            st.session_state['recording'] = False

    with col3:
        if st.button('🗑️ Clear Recording', use_container_width=True, key='clear_rec'):
            st.session_state['audio_data'] = None
            st.session_state['recording'] = False

# Real-time recording handler
if st.session_state.get('recording', False):
    if not SOUNDDEVICE_AVAILABLE:
        st.error('❌ Audio recording is not available. Please install PyAudio: `pip install pyaudio`')
        st.session_state['recording'] = False
    else:
        st.warning('⏺️ Recording in progress... Click "Stop Recording" button to finish.')
        
        # Record audio
        SAMPLE_RATE = 16000
        DURATION = 30  # max 30 seconds per recording
        
        try:
            st.info('🎙️ Listening... (up to 30 seconds)')
            audio_data = sd.rec(int(SAMPLE_RATE * DURATION), samplerate=SAMPLE_RATE, channels=1, dtype='float32')
            sd.wait()
            
            if audio_data is not None and len(audio_data) > 0:
                st.session_state['audio_data'] = audio_data
                st.session_state['recording'] = False
                st.success('✅ Recording complete!')
            
        except Exception as e:
            st.error(f'Recording failed: {str(e)}')
            st.info('💡 Make sure your microphone is connected and you have granted microphone permissions.')
            st.session_state['recording'] = False

# Display recorded audio if available
if st.session_state.get('audio_data') is not None:
    audio_data = st.session_state.get('audio_data')
    st.success('✅ Audio recorded successfully!')
    
    # Show playback
    audio_bytes = (audio_data * 32767).astype(np.int16).tobytes()
    st.audio(audio_bytes, sample_rate=16000, format='audio/wav')
else:
    st.info('ℹ️ No audio recorded yet. Use the buttons above to record.')

    st.divider()
    if st.button('🚀 Check Recitation', use_container_width=True, key='check_recitation'):
        audio_data = st.session_state.get('audio_data')
        
        if audio_data is None:
            st.error('❌ Please record audio first. Use the buttons above.')
        elif not st.session_state.get('fetched_verse', '').strip():
            st.error('❌ Please select a verse first.')
        else:
            st.session_state['should_check'] = True
    
    st.divider()

with tab3:
    if st.session_state.get('should_check'):
        audio_data = st.session_state.get('audio_data')
        correct_text = st.session_state.get('fetched_verse', '')
        
        if audio_data and correct_text:
            # Save recorded audio to temporary file
            import scipy.io.wavfile as wavfile
            
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp:
                tmp_path = tmp.name
                # Normalize audio to appropriate range for 16-bit
                audio_int16 = (audio_data.flatten() * 32767).astype(np.int16)
                wavfile.write(tmp_path, 16000, audio_int16)
            
            try:
                with st.spinner('🔄 Analyzing your recitation...'):
                    transcription, duration = transcribe_file(tmp_path, model_name='tarteel-ai/whisper-base-ar-quran')
            except Exception as e:
                st.error('❌ Transcription failed: ' + str(e))
                st.info('💡 **Tip**: Make sure your audio is clear and you have enough storage for the model (~1GB+).')
                transcription = ''
                duration = 0.0
            finally:
                try:
                    os.remove(tmp_path)
                except:
                    pass
            
            if transcription:
                # Display results side by side
                result_col1, result_col2 = st.columns(2)
                
                with result_col1:
                    st.markdown("### 👂 What You Said")
                    st.info(transcription)
                
                with result_col2:
                    st.markdown("### ✅ Correct Text")
                    st.success(correct_text)
                
                st.divider()
                
                # Analysis
                st.subheader('📊 Analysis & Feedback')
                result = word_diff_score(correct_text, transcription)
                feedback = analyze_mistakes_and_provide_feedback(result)
                
                # Accuracy display with progress bar
                accuracy = result['accuracy']
                col_acc1, col_acc2 = st.columns([2, 1])
                with col_acc1:
                    st.progress(min(accuracy / 100, 1.0))
                with col_acc2:
                    st.markdown(f"## {accuracy}%")
                
                # Overall assessment with color coding
                assessment = feedback['overall_assessment']
                if accuracy >= 95:
                    st.success(f"### {assessment}")
                elif accuracy >= 85:
                    st.info(f"### {assessment}")
                elif accuracy >= 70:
                    st.warning(f"### {assessment}")
                else:
                    st.error(f"### {assessment}")
                
                # Specific feedback
                if feedback['specific_tips']:
                    st.subheader('🎯 Specific Feedback')
                    for i, tip in enumerate(feedback['specific_tips'], 1):
                        st.write(f"**{i}.** {tip}")
                
                # Improvement areas
                if feedback['improvement_areas']:
                    st.subheader('📚 Improvement Suggestions')
                    for area in feedback['improvement_areas']:
                        st.write(f"• {area}")
                
                # Detailed differences (collapsible)
                with st.expander("🔍 View Detailed Analysis"):
                    st.write('Word-by-word comparison:')
                    for op, tw, hw in result['ops']:
                        status = "✅" if op == 'equal' else "❌"
                        st.write(f"{status} **{op.upper()}** — Expected: _{' '.join(tw) or '(none)'}_  |  Heard: _{' '.join(hw) or '(none)'}_")
                
                st.divider()
                
                # Action buttons
                col_action1, col_action2 = st.columns(2)
                with col_action1:
                    if st.button('🔄 Try Again', use_container_width=True):
                        st.session_state['audio_data'] = None
                        st.session_state['should_check'] = False
                        st.rerun()
                
                with col_action2:
                    if st.button('📖 Choose Different Verse', use_container_width=True):
                        st.session_state['audio_data'] = None
                        st.session_state['should_check'] = False
                        st.rerun()
    else:
        st.info("📌 Complete the steps above to see your analysis here.")
