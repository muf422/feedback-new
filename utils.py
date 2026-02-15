# utils.py - improved Arabic normalization and comparison + helper to make audio data-uri

import re
from difflib import SequenceMatcher
import base64
import unicodedata

# regex for Arabic diacritics (tashkeel)
_arabic_diacritics = re.compile('[\u0610-\u061A\u064B-\u065F\u06D6-\u06ED]')

def normalize_arabic_unicode(text):
    """
    Normalize Arabic Unicode characters to handle different representations
    of the same Arabic letters (e.g., different forms of Alif, Lam, etc.)
    """
    if not text:
        return text
    
    # Normalize Unicode to NFD (decomposed form)
    text = unicodedata.normalize('NFD', text)
    
    # Replace common Unicode variations with standard forms
    replacements = {
        # Alif variations
        '\u0622': '\u0627',  # Alif with madda → Alif
        '\u0623': '\u0627',  # Alif with hamza above → Alif
        '\u0625': '\u0627',  # Alif with hamza below → Alif
        '\u0627': '\u0627',  # Alif (standard)
        
        # Lam variations
        '\u0644': '\u0644',  # Lam (standard)
        
        # Ra variations
        '\u0631': '\u0631',  # Ra (standard)
        
        # Ha variations
        '\u0647': '\u0647',  # Ha (standard)
        
        # Mim variations
        '\u0645': '\u0645',  # Mim (standard)
        
        # Ya variations
        '\u064A': '\u064A',  # Ya (standard)
        '\u0649': '\u064A',  # Ya without dots → Ya
    }
    
    for old, new in replacements.items():
        text = text.replace(old, new)
    
    return text

def clean_text_ar(text):
    # remove diacritics and punctuation, keep Arabic letters
    if text is None:
        return ''
    text = str(text).strip()
    
    # Normalize Unicode variations first
    text = normalize_arabic_unicode(text)
    
    # remove tashkeel (diacritics)
    text = _arabic_diacritics.sub('', text)
    # remove non-Arabic characters (keep Arabic letters and spaces)
    text = re.sub(r'[^\u0600-\u06FF\s]', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def word_diff_score(target, hypothesis):
    t = clean_text_ar(target).split()
    h = clean_text_ar(hypothesis).split()
    
    # Use a more lenient comparison with autojunk=False for better matching
    matcher = SequenceMatcher(a=t, b=h, autojunk=False)
    matches = 0
    ops = []
    
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        ops.append((tag, t[i1:i2], h[j1:j2]))
        if tag == 'equal':
            matches += (i2 - i1)
        elif tag == 'replace':
            # For replacements, check if words are similar (fuzzy matching)
            for i in range(i1, i2):
                for j in range(j1, j2):
                    if i < len(t) and j < len(h):
                        # Calculate similarity between words
                        word_similarity = SequenceMatcher(None, t[i], h[j]).ratio()
                        if word_similarity > 0.7:  # 70% similarity threshold
                            matches += word_similarity
    
    total = max(len(t), 1)
    accuracy = matches / total * 100
    
    # Ensure accuracy is not negative and cap at 100%
    accuracy = max(0, min(100, accuracy))
    
    return {
        'target_words': t,
        'hyp_words': h,
        'ops': ops,
        'accuracy': round(accuracy, 2)
    }

def analyze_mistakes_and_provide_feedback(result):
    """
    Analyze the types of mistakes and provide specific improvement feedback
    """
    ops = result['ops']
    target_words = result['target_words']
    hyp_words = result['hyp_words']
    accuracy = result['accuracy']
    
    feedback = {
        'mistake_types': [],
        'specific_tips': [],
        'overall_assessment': '',
        'improvement_areas': []
    }
    
    # Analyze each operation
    for op, target_part, hyp_part in ops:
        if op == 'delete':
            feedback['mistake_types'].append('missing_words')
            feedback['specific_tips'].append(f"❌ Missing words: '{' '.join(target_part)}' - Practice these words separately")
            
        elif op == 'insert':
            feedback['mistake_types'].append('extra_words')
            feedback['specific_tips'].append(f"➕ Extra words: '{' '.join(hyp_part)}' - Focus on the correct text only")
            
        elif op == 'replace':
            feedback['mistake_types'].append('pronunciation_errors')
            for t_word, h_word in zip(target_part, hyp_part):
                if t_word and h_word:
                    # Analyze specific pronunciation issues
                    if len(t_word) != len(h_word):
                        feedback['specific_tips'].append(f"🔤 Length difference: '{t_word}' vs '{h_word}' - Check each letter pronunciation")
                    else:
                        # Character-by-character analysis
                        diff_chars = []
                        for i, (t_char, h_char) in enumerate(zip(t_word, h_word)):
                            if t_char != h_char:
                                diff_chars.append(f"position {i+1}: '{t_char}' → '{h_char}'")
                        
                        if diff_chars:
                            feedback['specific_tips'].append(f"🔍 Pronunciation: '{t_word}' - Focus on: {', '.join(diff_chars)}")
    
    # Overall assessment
    if accuracy >= 95:
        feedback['overall_assessment'] = "🌟 Excellent recitation! Very close to perfect."
    elif accuracy >= 85:
        feedback['overall_assessment'] = "✅ Good recitation with minor improvements needed."
    elif accuracy >= 70:
        feedback['overall_assessment'] = "📚 Good effort! Focus on the specific areas mentioned below."
    elif accuracy >= 50:
        feedback['overall_assessment'] = "🎯 Keep practicing! Review the correct pronunciation of each word."
    else:
        feedback['overall_assessment'] = "📖 Take your time. Practice each word slowly and clearly."
    
    # Improvement areas based on mistake types
    unique_mistakes = set(feedback['mistake_types'])
    
    if 'missing_words' in unique_mistakes:
        feedback['improvement_areas'].append("📝 Practice: Read the complete verse slowly, ensuring no words are skipped")
    
    if 'extra_words' in unique_mistakes:
        feedback['improvement_areas'].append("🎯 Focus: Stick to the exact text, avoid adding extra words")
    
    if 'pronunciation_errors' in unique_mistakes:
        feedback['improvement_areas'].append("🗣️ Pronunciation: Practice each Arabic letter sound individually")
    
    # Add general tips
    if accuracy < 80:
        feedback['improvement_areas'].append("⏰ Speed: Try reciting more slowly to improve accuracy")
        feedback['improvement_areas'].append("👂 Listening: Listen to a correct recitation and repeat")
    
    return feedback

def audio_file_to_data_uri(path, mime='audio/wav'):
    # read bytes and return data URI for embedding in HTML
    with open(path, 'rb') as f:
        b = f.read()
    b64 = base64.b64encode(b).decode('utf-8')
    return f'data:{mime};base64,' + b64
